"""mat_pyro.py — V2 Cinema Photoreal Inflator Canister, Pyro/Gas & Diegetic VFX Shaders (`car-airbag`)."""
from __future__ import annotations

from typing import Any
import car_airbag_contract as C
from mat_cabin import (
    add_bump,
    key_val,
    map_range,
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
    set_bsdf(bsdf, ("Base Color",), (0.24, 0.27, 0.31, 1.0)); set_bsdf(bsdf, ("Metallic",), 0.96)
    set_bsdf(bsdf, ("Anisotropic",), 0.58); set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.20)
    nt.links.new(mix_float(nt, fac_s=grain, a=0.18, b=0.30), bsdf.inputs["Roughness"])
    add_bump(nt, grain, bsdf, 0.14, 0.0004); return mat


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
    tc, mp, bb = texcoord(nt, root), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeBlackbody")
    mp.inputs["Scale"].default_value, bb.inputs["Temperature"].default_value = (2.8, 2.8, 0.85), 2800.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 34.0
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    n_arc = map_range(nt, noise(nt, mp.outputs["Vector"], 22.0, 8.0, 0.74, 2.6), 0.46, 0.76, 0.0, 1.0)
    fil = math_op(nt, "MULTIPLY", s0=map_range(nt, vor.outputs["Distance"], 0.0, 0.16, 1.0, 0.0), v1=0.95, clamp=True)
    mask = math_op(nt, "POWER", s0=math_op(nt, "MAXIMUM", s0=n_arc, s1=fil, clamp=True), v1=1.75, clamp=True)
    col = mix_rgba(nt, fac_s=mask, a=(1.0, 0.22, 0.01, 1.0), b_s=bb.outputs["Color"])
    fs = C.EV["squib_spark"]
    amp = _anim_val(nt, "Squib_Amp", ((1, 0.0), (fs - 4, 0.0), (fs, 26.0), (fs + 16, 16.0), (520, 13.0), (640, 15.0), (780, 8.5), (864, 2.0), (872, 0.0), (C.TOTAL_FRAMES, 0.0)))
    vis = math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=_fresnel_pow(nt, 0.45, 1.15, invert=True), s1=mask, clamp=True), s1=math_op(nt, "GREATER_THAN", s0=amp, v1=0.01), clamp=True)
    _emissive_translucent(nt, out, col, math_op(nt, "MULTIPLY", s0=amp, s1=mix_float(nt, fac_s=mask, a=0.25, b=1.45, clamp=False)), vis)
    return mat


def _mat_propellant_pellet(root: Any) -> Any:
    mat, nt, bsdf, _ = new_mat("Propellant_Pellet")
    tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 72.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    pat = mix_float(nt, fac=0.55, a_s=noise(nt, tc.outputs["Object"], 48.0, 7.0, 0.72), b_s=vor.outputs["Distance"])
    burn = _anim_val(nt, "Pellet_Burn", ((1, 0.0), (455, 0.0), (510, 0.48), (C.EV["rehook_pellet_burn"], 0.88), (C.EV["nitrogen_surge"], 1.0), (720, 0.90), (825, 0.12), (875, 0.0), (C.TOTAL_FRAMES, 0.0)))
    hot = math_op(nt, "MULTIPLY", s0=burn, s1=mix_float(nt, fac_s=pat, a=0.65, b=1.35, clamp=False), clamp=True)
    slate = mix_rgba(nt, fac_s=pat, a=(0.085, 0.092, 0.108, 1.0), b=(0.135, 0.148, 0.172, 1.0))
    nt.links.new(mix_rgba(nt, fac_s=hot, a_s=slate, b=(0.045, 0.025, 0.018, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_float(nt, fac_s=pat, a=0.66, b=0.78), bsdf.inputs["Roughness"])
    nt.links.new(mix_rgba(nt, fac_s=hot, a=(0.94, 0.16, 0.01, 1.0), b=(1.0, 0.34, 0.03, 1.0)), bsdf.inputs["Emission Color" if "Emission Color" in bsdf.inputs else "Emission"])
    nt.links.new(math_op(nt, "MULTIPLY", s0=hot, v1=14.0), bsdf.inputs["Emission Strength"])
    add_bump(nt, pat, bsdf, 0.34, 0.0009); return mat


def _mat_nitrogen_gas(root: Any) -> Any:
    mat, nt, _, out = new_mat("Nitrogen_Gas", with_bsdf=False)
    tc = texcoord(nt, root)
    plume = noise(nt, tc.outputs["Object"], 22.0, 7.0, 0.70, 1.35)
    wisp = map_range(nt, plume, 0.34, 0.78, 0.0, 1.0)
    core = _fresnel_pow(nt, 0.46, 1.8, invert=True)
    fn, fv = C.EV["nitrogen_surge"], C.EV["vent_open"]
    amp = _anim_val(nt, "N2_Surge", ((1, 0.0), (632, 0.0), (fn, 1.0), (760, 1.0), (862, 0.92), (872, 0.0), (1408, 0.0), (fv, 0.90), (1440, 1.0), (1560, 0.92), (1612, 0.45), (1624, 0.0), (C.TOTAL_FRAMES, 0.0)))
    alpha = math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=core, s1=mix_float(nt, fac_s=wisp, a=0.12, b=0.92), clamp=True), s1=amp, clamp=True)
    col = mix_rgba(nt, fac_s=wisp, a=(0.06, 0.76, 1.0, 1.0), b=(0.62, 0.96, 1.0, 1.0))
    _emissive_translucent(nt, out, col, math_op(nt, "MULTIPLY", s0=amp, v1=11.5), math_op(nt, "MULTIPLY", s0=alpha, v1=0.68, clamp=True))
    return mat


def _mat_cornstarch_powder(root: Any) -> Any:
    mat, nt, _, out = new_mat("Cornstarch_Powder", with_bsdf=False)
    tc, vol = texcoord(nt, root), nt.nodes.new("ShaderNodeVolumePrincipled")
    wisp = map_range(nt, noise(nt, tc.outputs["Object"], 8.0, 5.0, 0.58, 0.30), 0.32, 0.82, 0.0, 1.0)
    fc = C.EV["climax_peak"]
    dens = _anim_val(nt, "Powder_Dens", ((1, 0.0), (fc - 10, 0.0), (fc + 4, 0.18), (1085, 0.14), (1165, 0.05), (1220, 0.0), (C.TOTAL_FRAMES, 0.0)))
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.95, 0.93, 0.89, 1.0), 0.45
    nt.links.new(math_op(nt, "MULTIPLY", s0=wisp, s1=dens), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"]); return mat


def _mat_cornstarch_mote(root: Any) -> Any:
    mat, nt, bsdf, out = new_mat("Cornstarch_Mote")
    tc, fc = texcoord(nt, root), C.EV["climax_peak"]
    vis = _anim_val(nt, "Mote_Vis", ((1, 0.0), (fc - 6, 0.0), (fc + 4, 0.55), (1160, 0.22), (1220, 0.0), (C.TOTAL_FRAMES, 0.0)))
    set_bsdf(bsdf, ("Base Color",), (0.95, 0.93, 0.89, 1.0)); set_bsdf(bsdf, ("Roughness",), 0.72)
    set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.40); set_bsdf(bsdf, ("Emission Color", "Emission"), (0.98, 0.95, 0.88, 1.0))
    nt.links.new(math_op(nt, "MULTIPLY", s0=vis, v1=0.25), bsdf.inputs["Emission Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_op(nt, "MULTIPLY", s0=vis, s1=noise(nt, tc.outputs["Object"], 24.0, 3.0), clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out); return mat


def _mat_shockwave_crimson(root: Any) -> Any:
    mat, nt, _, out = new_mat("Shockwave_Crimson", with_bsdf=False)
    tc, wv = texcoord(nt, root), nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.rings_direction, wv.inputs["Scale"].default_value = "RINGS", "SPHERICAL", 16.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    fn = C.EV["no_vent_hit"]
    amp = _anim_val(nt, "Shock_Amp", ((1, 0.0), (1292, 0.0), (1295, 0.75), (fn, 1.0), (1325, 0.95), (1350, 0.55), (1365, 0.0), (C.TOTAL_FRAMES, 0.0)))
    alpha = math_op(nt, "MULTIPLY", s0=mix_float(nt, fac_s=wv.outputs["Fac"], a=0.42, b=1.0), s1=amp, clamp=True)
    _emissive_translucent(nt, out, (1.0, 0.022, 0.012, 1.0), math_op(nt, "MULTIPLY", s0=amp, v1=14.0), math_op(nt, "MULTIPLY", s0=alpha, v1=0.86, clamp=True))
    return mat


def _mat_vent_arrow_cyan(root: Any) -> Any:
    mat, nt, _, out = new_mat("Vent_Arrow_Cyan", with_bsdf=False)
    tc = texcoord(nt, root)
    shimmer = mix_float(nt, fac_s=noise(nt, tc.outputs["Object"], 18.0, 3.0), a=0.82, b=1.0)
    fv = C.EV["vent_open"]
    amp = _anim_val(nt, "VentArrow_Amp", ((1, 0.0), (1410, 0.0), (fv, 0.95), (1435, 1.0), (1585, 1.0), (1620, 0.25), (1625, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _emissive_translucent(nt, out, (0.18, 0.88, 1.0, 1.0), math_op(nt, "MULTIPLY", s0=amp, v1=9.0), math_op(nt, "MULTIPLY", s0=amp, s1=shimmer, clamp=True))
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
    tc, vor = texcoord(nt, root), nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 85.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    n_hot = map_range(nt, noise(nt, tc.outputs["Object"], 48.0, 6.0, 0.70, 0.65), 0.32, 0.72, 0.0, 1.0)
    vein = map_range(nt, vor.outputs["Distance"], 0.0, 0.18, 1.0, 0.0)
    magma = math_op(nt, "MAXIMUM", s0=n_hot, s1=vein, clamp=True)
    fh = C.EV["hook_seam_glow"]
    amp = _anim_val(nt, "HubSeam_Amp", ((1, 0.0), (24, 0.0), (fh, 1.0), (56, 1.0), (78, 0.95), (80, 0.0), (C.TOTAL_FRAMES, 0.0)))
    set_bsdf(bsdf, ("Base Color",), (0.022, 0.014, 0.012, 1.0)); set_bsdf(bsdf, ("Roughness",), 0.56)
    col = mix_rgba(nt, fac_s=magma, a=(0.90, 0.12, 0.008, 1.0), b=(1.0, 0.34, 0.032, 1.0))
    nt.links.new(col, bsdf.inputs["Emission Color" if "Emission Color" in bsdf.inputs else "Emission"])
    nt.links.new(math_op(nt, "MULTIPLY", s0=math_op(nt, "MULTIPLY", s0=amp, v1=14.0), s1=mix_float(nt, fac_s=magma, a=0.30, b=1.35, clamp=False)), bsdf.inputs["Emission Strength"])
    add_bump(nt, magma, bsdf, 0.28, 0.0008, invert=True); return mat


def build_pyro_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build Stage 2 macro inflator canister & Stage 1/2 V2 pyrotechnic/diegetic VFX shaders."""
    r1, r2, rh = pick_root(roots, "stage1"), pick_root(roots, "stage2"), pick_root(roots, "hero", "stage1")
    return {
        "Canister_Steel": _mat_canister_steel(r2), "MEMS_Gold": _mat_mems_gold(r1), "Squib_Spark": _mat_squib_spark(r2),
        "Propellant_Pellet": _mat_propellant_pellet(r2), "Nitrogen_Gas": _mat_nitrogen_gas(r2),
        "Cornstarch_Powder": _mat_cornstarch_powder(rh), "Cornstarch_Mote": _mat_cornstarch_mote(rh),
        "Shockwave_Crimson": _mat_shockwave_crimson(rh), "Vent_Arrow_Cyan": _mat_vent_arrow_cyan(rh),
        "Odometer_Metal": _mat_odometer_metal(rh), "Odometer_Glow": _mat_odometer_glow(), "Hub_Seam_Glow": _mat_hub_seam_glow(rh),
    }
