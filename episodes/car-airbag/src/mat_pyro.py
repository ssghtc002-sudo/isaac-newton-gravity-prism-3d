"""mat_pyro.py — Macro Inflator Canister, Pyro/Gas & Diegetic VFX Shaders (`car-airbag`)."""
from __future__ import annotations

from typing import Any
import car_airbag_contract as C
from mat_cabin import (
    add_bump,
    key_val,
    math_op,
    mix_float,
    mix_rgba,
    new_mat,
    noise,
    pick_root,
    set_bsdf,
    shadow_bypass,
    texcoord,
)


def _anim_val(nt: Any, name: str, keys: tuple[tuple[int, float], ...]) -> Any:
    nd = nt.nodes.new("ShaderNodeValue")
    nd.name = name
    for fr, v in keys:
        key_val(nd.outputs[0], fr, v)
    return nd.outputs[0]


def _fresnel_pow(nt: Any, blend: float = 0.45, power: float = 1.6, invert: bool = True) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    base = math_op(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True) if invert else lw.outputs["Facing"]
    return math_op(nt, "POWER", s0=base, v1=power, clamp=True)


def _emissive_translucent(nt: Any, out: Any, col_s: Any, strength_s: Any, alpha_s: Any) -> None:
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col_s, em.inputs["Color"]) if hasattr(col_s, "node") else setattr(em.inputs["Color"], "default_value", col_s)
    nt.links.new(strength_s, em.inputs["Strength"]) if hasattr(strength_s, "node") else setattr(em.inputs["Strength"], "default_value", float(strength_s))
    nt.links.new(alpha_s, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)


def _mat_canister_steel(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Canister_Steel")
    tc, wv = texcoord(nt, root), nt.nodes.new("ShaderNodeTexWave")
    wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "Z", 320.0, 0.4
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    grain = mix_float(nt, fac=0.35, a_s=wv.outputs["Fac"], b_s=noise(nt, tc.outputs["Object"], 85.0, 6.0, 0.6))
    set_bsdf(bsdf, ("Base Color",), (0.56, 0.59, 0.63, 1.0)); set_bsdf(bsdf, ("Metallic",), 0.96)
    set_bsdf(bsdf, ("Anisotropic",), 0.58); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.20)
    nt.links.new(mix_float(nt, fac_s=grain, a=0.14, b=0.28), bsdf.inputs["Roughness"])
    add_bump(nt, grain, bsdf, 0.12, 0.0004); return mat


def _mat_mems_gold(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("MEMS_Gold")
    tc = texcoord(nt, root)
    gr = noise(nt, tc.outputs["Object"], 180.0, 5.0, 0.5)
    set_bsdf(bsdf, ("Base Color",), (0.95, 0.76, 0.42, 1.0)); set_bsdf(bsdf, ("Metallic",), 1.0)
    nt.links.new(mix_float(nt, fac_s=gr, a=0.11, b=0.20), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.72, 0.18, 1.0))
    fp = C.EV["mems_pulse_start"]
    pulse = _anim_val(nt, "MEMS_Pulse", ((1, 0.15), (fp - 6, 0.15), (fp + 4, 9.5), (285, 8.5), (305, 0.25), (C.TOTAL_FRAMES, 0.15)))
    nt.links.new(pulse, bsdf.inputs["Emission Strength"]); return mat


def _mat_squib_spark(root: Any) -> Any:
    mat, nt, _, out = new_mat("Squib_Spark", with_bsdf=False)
    tc, bb = texcoord(nt, root), nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 2200.0
    turb = noise(nt, tc.outputs["Object"], 55.0, 5.0, 0.65, 0.4)
    core = _fresnel_pow(nt, 0.42, 1.4, invert=True)
    col = mix_rgba(nt, fac_s=core, a_s=bb.outputs["Color"], b=(1.0, 0.90, 0.65, 1.0))
    fs = C.EV["squib_spark"]
    amp = _anim_val(nt, "Squib_Amp", ((1, 0.0), (fs - 4, 0.0), (fs, 24.0), (fs + 14, 14.0), (520, 7.5), (568, 2.5), (574, 0.0), (C.TOTAL_FRAMES, 0.0)))
    vis = math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=core, s1=turb, clamp=True), s1=math_op(nt, "GREATER_THAN", s0=amp, v1=0.01), clamp=True)
    _emissive_translucent(nt, out, col, math_op(nt, "MULTIPLY", s0=amp, s1=mix_float(nt, fac_s=turb, a=0.65, b=1.35, clamp=False)), vis)
    return mat


def _mat_propellant_pellet(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Propellant_Pellet")
    tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 64.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    pat = mix_float(nt, fac=0.55, a_s=noise(nt, tc.outputs["Object"], 42.0, 6.0, 0.65), b_s=vor.outputs["Distance"])
    burn = _anim_val(nt, "Pellet_Burn", ((1, 0.0), (455, 0.0), (510, 0.38), (C.EV["rehook_pellet_burn"], 0.85), (C.EV["nitrogen_surge"], 1.0), (720, 0.68), (830, 0.08), (875, 0.0), (C.TOTAL_FRAMES, 0.0)))
    hot = math_op(nt, "MULTIPLY", s0=burn, s1=mix_float(nt, fac_s=pat, a=0.55, b=1.35, clamp=False), clamp=True)
    nt.links.new(mix_rgba(nt, fac_s=hot, a=(0.28, 0.29, 0.31, 1.0), b=(0.12, 0.04, 0.02, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=pat, a=0.72, b=0.88), bsdf.inputs["Roughness"])
    nt.links.new(mix_rgba(nt, fac_s=hot, a=(0.85, 0.14, 0.01, 1.0), b=(1.0, 0.42, 0.04, 1.0)), bsdf.inputs["Emission Color" if "Emission Color" in bsdf.inputs else "Emission"])
    nt.links.new(math_op(nt, "MULTIPLY", s0=hot, v1=14.0), bsdf.inputs["Emission Strength"])
    add_bump(nt, pat, bsdf, 0.24, 0.0008); return mat


def _mat_nitrogen_gas(root: Any) -> Any:
    mat, nt, _, out = new_mat("Nitrogen_Gas", with_bsdf=False)
    tc = texcoord(nt, root)
    plume = noise(nt, tc.outputs["Object"], 14.0, 5.0, 0.62, 0.55)
    core = _fresnel_pow(nt, 0.50, 1.8, invert=True)
    fp, fn, fv = C.EV["rehook_pellet_burn"], C.EV["nitrogen_surge"], C.EV["vent_open"]
    amp = _anim_val(nt, "N2_Surge", ((1, 0.0), (fp - 6, 0.0), (fp + 10, 0.65), (fn, 1.0), (860, 0.90), (872, 0.0), (fv - 6, 0.0), (fv + 12, 0.72), (1605, 0.28), (1625, 0.0), (C.TOTAL_FRAMES, 0.0)))
    alpha = math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=core, s1=plume, clamp=True), s1=amp, clamp=True)
    col = mix_rgba(nt, fac_s=plume, a=(0.08, 0.68, 0.96, 1.0), b=(0.48, 0.94, 1.0, 1.0))
    _emissive_translucent(nt, out, col, math_op(nt, "MULTIPLY", s0=amp, v1=5.2), math_op(nt, "MULTIPLY", s0=alpha, v1=0.68, clamp=True))
    return mat


def _mat_cornstarch_powder(root: Any) -> Any:
    mat, nt, _, out = new_mat("Cornstarch_Powder", with_bsdf=False)
    tc, vol = texcoord(nt, root), nt.nodes.new("ShaderNodeVolumePrincipled")
    wisp = noise(nt, tc.outputs["Object"], 6.5, 5.0, 0.60, 0.25)
    fc = C.EV["climax_peak"]
    dens = _anim_val(nt, "Powder_Dens", ((1, 0.0), (fc - 8, 0.0), (fc + 6, 2.2), (1120, 1.45), (1410, 0.95), (1680, 0.55), (1745, 0.0), (C.TOTAL_FRAMES, 0.0)))
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.96, 0.94, 0.89, 1.0), 0.62
    nt.links.new(math_op(nt, "MULTIPLY", s0=wisp, s1=dens), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"]); return mat


def _mat_cornstarch_mote(root: Any) -> Any:
    mat, nt, bsdf, out = new_mat("Cornstarch_Mote")
    tc = texcoord(nt, root)
    fc = C.EV["climax_peak"]
    vis = _anim_val(nt, "Mote_Vis", ((1, 0.0), (fc - 6, 0.0), (fc + 4, 0.72), (1690, 0.48), (1745, 0.0), (C.TOTAL_FRAMES, 0.0)))
    set_bsdf(bsdf, ("Base Color",), (0.96, 0.94, 0.89, 1.0)); set_bsdf(bsdf, ("Roughness",), 0.72)
    set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.45)
    set_bsdf(bsdf, ("Emission Color", "Emission"), (0.98, 0.95, 0.88, 1.0))
    nt.links.new(math_op(nt, "MULTIPLY", s0=vis, v1=0.35), bsdf.inputs["Emission Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_op(nt, "MULTIPLY", s0=vis, s1=noise(nt, tc.outputs["Object"], 24.0, 3.0), clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out); return mat


def _mat_shockwave_crimson(root: Any) -> Any:
    mat, nt, _, out = new_mat("Shockwave_Crimson", with_bsdf=False)
    tc, wv = texcoord(nt, root), nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.rings_direction, wv.inputs["Scale"].default_value = "RINGS", "SPHERICAL", 16.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    edge = _fresnel_pow(nt, 0.55, 1.5, invert=False)
    fn = C.EV["no_vent_hit"]
    amp = _anim_val(nt, "Shock_Amp", ((1, 0.0), (fn - 8, 0.0), (fn, 1.0), (fn + 22, 0.75), (1365, 0.0), (C.TOTAL_FRAMES, 0.0)))
    alpha = math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=edge, s1=wv.outputs["Fac"], clamp=True), s1=amp, clamp=True)
    _emissive_translucent(nt, out, (0.96, 0.07, 0.05, 1.0), math_op(nt, "MULTIPLY", s0=amp, v1=11.0), math_op(nt, "MULTIPLY", s0=alpha, v1=0.82, clamp=True))
    return mat


def _mat_vent_arrow_cyan(root: Any) -> Any:
    mat, nt, _, out = new_mat("Vent_Arrow_Cyan", with_bsdf=False)
    tc = texcoord(nt, root)
    shimmer = mix_float(nt, fac_s=noise(nt, tc.outputs["Object"], 18.0, 3.0), a=0.75, b=1.0)
    fv = C.EV["vent_open"]
    amp = _anim_val(nt, "VentArrow_Amp", ((1, 0.0), (fv - 6, 0.0), (fv + 6, 1.0), (1605, 1.0), (1624, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _emissive_translucent(nt, out, (0.20, 0.88, 1.0, 1.0), math_op(nt, "MULTIPLY", s0=amp, v1=2.4), math_op(nt, "MULTIPLY", s0=amp, s1=shimmer, clamp=True))
    return mat


def _mat_odometer_metal(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Odometer_Metal")
    tc = texcoord(nt, root)
    br = noise(nt, tc.outputs["Object"], 45.0, 5.0, 0.6)
    set_bsdf(bsdf, ("Base Color",), (0.04, 0.045, 0.055, 1.0)); set_bsdf(bsdf, ("Metallic",), 0.92); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    nt.links.new(mix_float(nt, fac_s=br, a=0.22, b=0.32), bsdf.inputs["Roughness"]); add_bump(nt, br, bsdf, 0.08, 0.0004); return mat


def _mat_odometer_glow() -> Any:
    mat, nt, bsdf, _ = new_mat("Odometer_Glow")
    fn, fv = C.EV["no_vent_hit"], C.EV["vent_open"]
    red_f = _anim_val(nt, "Odo_Red", ((1, 0.0), (fn - 8, 0.0), (fn, 1.0), (1362, 1.0), (1375, 0.0), (C.TOTAL_FRAMES, 0.0)))
    cyan_f = _anim_val(nt, "Odo_Cyan", ((1, 0.0), (fv - 6, 0.0), (fv + 8, 1.0), (1735, 1.0), (1765, 0.0), (C.TOTAL_FRAMES, 0.0)))
    c_warn = mix_rgba(nt, fac_s=red_f, a=(1.0, 0.72, 0.18, 1.0), b=(1.0, 0.14, 0.10, 1.0))
    col = mix_rgba(nt, fac_s=cyan_f, a_s=c_warn, b=(0.24, 0.92, 1.0, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"]); set_bsdf(bsdf, ("Roughness",), 0.18)
    nt.links.new(col, bsdf.inputs["Emission Color" if "Emission Color" in bsdf.inputs else "Emission"])
    set_bsdf(bsdf, ("Emission Strength",), 2.1); return mat


def _mat_hub_seam_glow(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Hub_Seam_Glow")
    tc = texcoord(nt, root)
    hot = noise(nt, tc.outputs["Object"], 38.0, 5.0, 0.65)
    fh, fc = C.EV["hook_seam_glow"], C.EV["climax_peak"]
    amp = _anim_val(nt, "HubSeam_Amp", ((1, 0.5), (fh, 7.2), (74, 5.8), (82, 0.0), (972, 0.0), (fc - 4, 8.8), (fc + 10, 0.0), (1755, 0.0), (C.TOTAL_FRAMES, 0.5)))
    set_bsdf(bsdf, ("Base Color",), (0.04, 0.02, 0.015, 1.0)); set_bsdf(bsdf, ("Roughness",), 0.42)
    nt.links.new(mix_rgba(nt, fac_s=hot, a=(0.95, 0.18, 0.02, 1.0), b=(1.0, 0.58, 0.10, 1.0)), bsdf.inputs["Emission Color" if "Emission Color" in bsdf.inputs else "Emission"])
    nt.links.new(math_op(nt, "MULTIPLY", s0=amp, s1=mix_float(nt, fac_s=hot, a=0.7, b=1.3, clamp=False)), bsdf.inputs["Emission Strength"]); return mat


def build_pyro_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build Stage 2 macro inflator canister & Stage 1/2 pyrotechnic/diegetic VFX shaders."""
    r1, r2, rh = pick_root(roots, "stage1"), pick_root(roots, "stage2"), pick_root(roots, "hero", "stage1")
    return {
        "Canister_Steel": _mat_canister_steel(r2), "MEMS_Gold": _mat_mems_gold(r1), "Squib_Spark": _mat_squib_spark(r2),
        "Propellant_Pellet": _mat_propellant_pellet(r2), "Nitrogen_Gas": _mat_nitrogen_gas(r2),
        "Cornstarch_Powder": _mat_cornstarch_powder(rh), "Cornstarch_Mote": _mat_cornstarch_mote(rh),
        "Shockwave_Crimson": _mat_shockwave_crimson(rh), "Vent_Arrow_Cyan": _mat_vent_arrow_cyan(rh),
        "Odometer_Metal": _mat_odometer_metal(rh), "Odometer_Glow": _mat_odometer_glow(), "Hub_Seam_Glow": _mat_hub_seam_glow(rh),
    }
