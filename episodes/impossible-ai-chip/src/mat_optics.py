"""
mat_optics.py — Calibrated AgX-Safe Optical, Silicon Wafer & LPP EUV Laser-Plasma
Cycles Shaders for `impossible-ai-chip` (zero blown-white screen).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import chip_contract as C
from mat_nodes import (
    _add_bump,
    _grid_axis_mask,
    _key_val,
    _make_texcoord,
    _map_range,
    _math,
    _mix_float,
    _mix_rgba,
    _new_material,
    _noise,
    _pick_root,
    _set_bsdf,
    _wrap_shadow_bypass,
)


def _new_emissive_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def _fresnel_core(nt: Any, blend: float, power: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return _math(nt, "POWER", s0=_math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], use_clamp=True), v1=power, use_clamp=True)


def _build_silicon_die(local_root: Any) -> Any:
    """Mirror-rainbow wafer (`Metallic=0.95, Roughness=0.055`) + golden nano-circuit canyons (`0.25 -> 1.85` in Beat 1C)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Silicon_Die")
    tc, mp, wv, lw = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeLayerWeight")
    mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = (0.0, 0.0, 0.663), (42.0, 42.0, 42.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "X", 3.6, 0.65
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    lw.inputs["Blend"].default_value = 0.42

    _, _, f_lw, f_wv, ph_raw = _mix_float(nt, fac=0.46)
    nt.links.new(lw.outputs["Facing"], f_lw)
    nt.links.new(wv.outputs["Fac"], f_wv)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.12, 0.72, 0.92, 1.0)
    el[1].position, el[1].color = 0.30, (0.44, 0.20, 0.90, 1.0)
    for pos, col in ((0.58, (0.92, 0.70, 0.20, 1.0)), (0.82, (0.12, 0.82, 0.48, 1.0)), (1.00, (0.14, 0.74, 0.92, 1.0))):
        e = el.new(pos)
        e.color = col
    nt.links.new(_math(nt, "FRACT", s0=ph_raw), ramp.inputs["Fac"])

    _, _, _, b_irid, c_wafer = _mix_rgba(nt, fac=0.56, color_a=(0.50, 0.54, 0.62, 1.0))
    nt.links.new(ramp.outputs["Color"], b_irid)
    nt.links.new(c_wafer, bsdf.inputs["Base Color"])

    sep, vb, sc = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    vb.distance, vb.inputs["Scale"].default_value, vb.inputs["Randomness"].default_value = "CHEBYCHEV", 320.0, 0.20
    nt.links.new(tc.outputs["Object"], vb.inputs["Vector"])
    nt.links.new(vb.outputs["Color"], sc.inputs["Color"])

    sm_grid = _math(nt, "MAXIMUM", s0=_grid_axis_mask(nt, sep.outputs["X"], 0.0022, 0.000055, 0.000025), s1=_grid_axis_mask(nt, sep.outputs["Y"], 0.0022, 0.000055, 0.000025), use_clamp=True)
    nano_grid = _math(nt, "MAXIMUM", s0=_grid_axis_mask(nt, sep.outputs["X"], 0.00035, 0.000022, 0.000012), s1=_grid_axis_mask(nt, sep.outputs["Y"], 0.00035, 0.000022, 0.000012), use_clamp=True)
    nano_mod = _math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=nano_grid, s1=_map_range(nt, sc.outputs["Red"], 0.15, 0.90, 0.35, 1.0), use_clamp=True), v1=0.72, use_clamp=True)
    lattice = _math(nt, "MAXIMUM", s0=sm_grid, s1=nano_mod, use_clamp=True)
    _add_bump(nt, lattice, bsdf, 0.14, 0.00008, invert=True)

    _, f_em, _, _, em_col = _mix_rgba(nt, color_a=(0.98, 0.54, 0.09, 1.0), color_b=(1.00, 0.82, 0.34, 1.0))
    nt.links.new(sm_grid, f_em)
    em_in = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
    nt.links.new(em_col, bsdf.inputs[em_in])

    val_pulse = nt.nodes.new("ShaderNodeValue")
    val_pulse.name = "SiliconDie_NanoGatePulse"
    f_1c_s, f_1c_e = C.SUBSHOTS["1C"]  # (193, 300)
    f_peak = C.EV.get("nanogrid_pulse", 210)
    for fr, st in ((1, 0.25), (f_1c_s - 4, 0.25), (f_1c_s + 6, 1.15), (f_peak, 1.85), (255, 1.85), (f_1c_e - 8, 1.45), (f_1c_e + 1, 0.25), (C.TOTAL_FRAMES, 0.25)):
        _key_val(val_pulse.outputs[0], max(1, min(C.TOTAL_FRAMES, fr)), st)
    nt.links.new(_math(nt, "MULTIPLY", s0=lattice, s1=val_pulse.outputs[0]), bsdf.inputs["Emission Strength"])

    _set_bsdf(bsdf, ("Metallic",), 0.95)
    _set_bsdf(bsdf, ("Roughness",), 0.055)
    _set_bsdf(bsdf, ("Anisotropic",), 0.28)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.80)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.03)
    return mat


def _build_glass_visor(local_root: Any) -> Any:
    mat, nt, bsdf, out = _new_material("Mat_Chip_Glass_Visor")
    tc = _make_texcoord(nt, local_root)
    nt.links.new(_map_range(nt, _noise(nt, tc.outputs["Object"], 45.0, 2.0).outputs["Fac"], 0.0, 1.0, 0.022, 0.038), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ("Base Color",), (0.94, 0.98, 1.00, 1.0))
    _set_bsdf(bsdf, ("IOR",), 1.50)
    _set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 0.92)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    for lk in list(out.inputs["Surface"].links):
        nt.links.remove(lk)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_molten_tin(local_root: Any) -> Any:
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Molten_Tin")
    tc = _make_texcoord(nt, local_root)
    rip = _noise(nt, tc.outputs["Object"], 65.0, 3.0, 0.55, 0.35).outputs["Fac"]
    nt.links.new(_map_range(nt, rip, 0.0, 1.0, 0.015, 0.026), bsdf.inputs["Roughness"])
    _add_bump(nt, rip, bsdf, 0.025, 0.00005)
    _set_bsdf(bsdf, ("Base Color",), (0.91, 0.94, 0.97, 1.0))
    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.01)
    return mat


def _build_zeiss_mirror(local_root: Any) -> Any:
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Zeiss_Mirror")
    _make_texcoord(nt, local_root)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    _, f_e, _, _, c_mir = _mix_rgba(nt, color_a=(0.84, 0.91, 0.98, 1.0), color_b=(0.64, 0.74, 0.98, 1.0))
    nt.links.new(lw.outputs["Facing"], f_e)
    nt.links.new(c_mir, bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Roughness",), 0.008)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.65)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.005)
    return mat


def _build_laser_beam_red(local_root: Any) -> Any:
    """Ruby-orange `CO₂` laser (`Emission=5.5`, `Transparent + Emission` fresnel core, shadow-bypassed)."""
    mat, nt, out = _new_emissive_mat("Mat_Chip_Laser_Beam_Red")
    tc = _make_texcoord(nt, local_root)
    core = _fresnel_core(nt, 0.38, 1.65)
    _, cf, _, _, beam_col = _mix_rgba(nt, color_a=(1.00, 0.16, 0.04, 1.0), color_b=(1.00, 0.54, 0.18, 1.0))
    nt.links.new(core, cf)

    val_str = nt.nodes.new("ShaderNodeValue")
    val_str.name = "CO2Laser_Strength"
    f_p1, f_p2 = C.EV.get("laser_pulse_1", 745), C.EV.get("laser_pulse_2_plasma", 876)
    for fr, st in ((1, 5.5), (f_p1 - 4, 5.5), (f_p1, 6.8), (f_p1 + 14, 5.5), (f_p2 - 4, 5.5), (f_p2, 7.4), (f_p2 + 18, 5.5), (C.TOTAL_FRAMES, 5.5)):
        _key_val(val_str.outputs[0], max(1, min(C.TOTAL_FRAMES, fr)), st)

    shimmer = _map_range(nt, _noise(nt, tc.outputs["Object"], 42.0, 4.0).outputs["Fac"], 0.0, 1.0, 0.90, 1.08)
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(beam_col, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=core, s1=shimmer), s1=val_str.outputs[0]), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    _wrap_shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_euv_plasma(local_root: Any) -> Any:
    """Calibrated AgX-safe `220,000°C` `13.5 nm` EUV Plasma Star (`Emission=5.2`, peaking `6.8` on `f=876..905`)."""
    mat, nt, out = _new_emissive_mat("Mat_Chip_EUV_Plasma")
    tc = _make_texcoord(nt, local_root)
    noise = _noise(nt, tc.outputs["Object"], 14.5, 8.0, 0.62, 1.35)
    noise.noise_dimensions = "4D"
    for fr, wv in ((1, 0.0), (630, 0.5), (1050, 9.5), (C.TOTAL_FRAMES, 12.0)):
        _key_val(noise.inputs["W"], fr, wv)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    _, _, fc, ft, p_grad = _mix_float(nt, fac=0.36, clamp_result=True)
    nt.links.new(_math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], use_clamp=True), fc)
    nt.links.new(noise.outputs["Fac"], ft)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.08, 0.38, 1.00, 1.0)  # Electric UV-cyan outer corona
    e_mid = el.new(0.45)
    e_mid.color = (0.38, 0.12, 0.95, 1.0)                        # Deep 13.5 nm violet filaments
    el[1].position, el[1].color = 0.85, (0.82, 0.72, 1.00, 1.0)  # Bright violet-white core
    nt.links.new(p_grad, ramp.inputs["Fac"])

    val_base = nt.nodes.new("ShaderNodeValue")
    val_base.name = "EUV_Plasma_Emission"
    for fr, st in ((1, 5.2), (874, 5.2), (876, 6.8), (905, 6.8), (935, 5.5), (1050, 5.2), (C.TOTAL_FRAMES, 5.2)):
        _key_val(val_base.outputs[0], fr, st)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", s0=val_base.outputs[0], s1=_map_range(nt, p_grad, 0.0, 1.0, 0.55, 1.00)), em.inputs["Strength"])
    _wrap_shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_euv_beam_violet(local_root: Any) -> Any:
    """Soft `Transparent + Emission` (`Strength=1.6`, grazing fade) so the Zeiss mirror clearly shines through."""
    mat, nt, out = _new_emissive_mat("Mat_Chip_EUV_Beam_Violet")
    tc = _make_texcoord(nt, local_root)
    cone = _fresnel_core(nt, 0.45, 2.10)
    caustic = _map_range(nt, _noise(nt, tc.outputs["Object"], 24.0, 4.0).outputs["Fac"], 0.0, 1.0, 0.86, 1.04)
    _, cf, _, _, c_beam = _mix_rgba(nt, color_a=(0.36, 0.16, 0.98, 1.0), color_b=(0.52, 0.38, 1.00, 1.0))
    nt.links.new(cone, cf)

    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(c_beam, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=cone, s1=caustic), v1=1.6), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    _wrap_shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def build_optical_materials(roots: dict[str, Any]) -> dict[str, Any]:
    r_die = _pick_root(roots, "die", "silicon_die", "gpu")
    r_euv = _pick_root(roots, "euv", "euv_mini", "mat")
    r_tin = _pick_root(roots, "tin", "droplet", "plasma", "stage2")
    r_plasma = _pick_root(roots, "plasma", "euv_plasma", "stage2")
    r_mirror = _pick_root(roots, "mirror", "zeiss_mirror", "germany_mirror", "stage2")
    return {
        "silicon_die": _build_silicon_die(r_die),
        "glass_visor": _build_glass_visor(r_euv),
        "molten_tin": _build_molten_tin(r_tin),
        "zeiss_mirror": _build_zeiss_mirror(r_mirror),
        "laser_beam_red": _build_laser_beam_red(r_plasma),
        "euv_plasma": _build_euv_plasma(r_plasma),
        "euv_beam_violet": _build_euv_beam_violet(r_plasma),
    }
