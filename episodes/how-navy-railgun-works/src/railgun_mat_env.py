"""railgun_mat_env.py — Realistic Deep Navy Ocean, Painted Haze-Grey Warship Steel, Diamond-Plate Deck & HV Bay Shaders (<= 220 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import railgun_mat_vfx as MV

RGBA = MV.RGBA
NAVAL_SPEC: RGBA = (0.18, 0.21, 0.24, 1.0)


def _fetch_pbr(primary: tuple[str, str], fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in ((primary, fallback) if fallback else (primary,)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _find_bsdf(nt: Any) -> Any:
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _tex_noise(nt: Any, vec: Any, scale: float, *, detail: float = 8.0, rough: float = 0.62, dist: float = 0.0, ntype: str = "FBM") -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    if hasattr(ns, "noise_type"):
        ns.noise_type = ntype
    ns.inputs["Scale"].default_value = float(scale)
    ns.inputs["Detail"].default_value = float(detail)
    ns.inputs["Roughness"].default_value = float(rough)
    ns.inputs["Distortion"].default_value = float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
    return ns.outputs["Fac"]


def build_ocean_water_uv() -> bpy.types.Material:
    """Realistic deep North Atlantic navy ocean (`Rough 0.08-0.16`, multi-scale Noise+Multifractal swell/chop bump, subtle whitecaps)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Rail_OceanWaterUV", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = tc.outputs["UV"]

    # Anisotropic wind-stretched UV for directional ocean swells + isotropic cross-chop & fine capillary ripples
    mp_sw = nt.nodes.new("ShaderNodeMapping")
    mp_sw.inputs["Scale"].default_value = (0.85, 2.35, 1.0)
    nt.links.new(uv, mp_sw.inputs["Vector"])

    swell_a = _tex_noise(nt, mp_sw.outputs["Vector"], 1.45, detail=7.5, rough=0.60, dist=0.55, ntype="MULTIFRACTAL")
    swell_b = MV.domain_warped_noise(nt, uv, 0.72, 0.35, 3.8, detail=8.0, rough=0.64, dist=0.85)
    chop = _tex_noise(nt, uv, 19.5, detail=8.0, rough=0.68, dist=0.35, ntype="FBM")
    capillary = _tex_noise(nt, uv, 76.0, detail=6.5, rough=0.62, dist=0.15, ntype="FBM")

    swell_mix = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", swell_a, v1=0.55), MV.math_n(nt, "MULTIPLY", swell_b, v1=0.45), clamp=True)
    wave_h = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", swell_mix, v1=0.48), MV.math_n(nt, "MULTIPLY", chop, v1=0.34))
    wave_h = MV.math_n(nt, "ADD", wave_h, MV.math_n(nt, "MULTIPLY", capillary, v1=0.18))

    # Deep navy trough -> slate blue-navy slope, subtle wind-blown whitecap foam ONLY on sharp wave crests
    sea_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, swell_mix, 0.18, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (0.0020, 0.011, 0.030, 1.0), (0.0060, 0.028, 0.056, 1.0))
    crest = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", swell_mix, v1=0.65), MV.math_n(nt, "MULTIPLY", chop, v1=0.35)), 0.72, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    foam_break = _tex_noise(nt, uv, 42.0, detail=6.0, rough=0.72, ntype="FBM")
    foam_f = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", crest, MV.map_range(nt, foam_break, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), v1=0.32, clamp=True)

    nt.links.new(MV.mix_n(nt, "RGBA", foam_f, (0.006, 0.028, 0.056, 1.0), (0.78, 0.86, 0.92, 1.0), a_sock=sea_c), bsdf.inputs["Base Color"])
    # Calibrated maritime roughness 0.085..0.155 across chop/swell (ZERO mirror clearcoat!), rising to 0.52 on whitecap foam
    r_water = MV.map_range(nt, chop, 0.15, 0.85, 0.085, 0.155, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", foam_f, 0.12, 0.54, a_sock=r_water), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.333), (("Specular IOR Level", "Specular"), 0.56), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, wave_h, bsdf, strength=0.85, distance=0.28)
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_destroyer_hull_steel(env_r: Any) -> bpy.types.Material:
    """Painted US Navy Haze-Grey #27 weathered steel plating (panel seams, rivets, vertical salt streaks; ZERO concrete stucco!)."""
    old = bpy.data.materials.get("Mat_Rail_DestroyerHullGrey")
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name="Mat_Rail_DestroyerHullGrey", maps=_fetch_pbr(("ambientcg", "MetalPlates013"), ("ambientcg", "Metal049A")),
        scale=0.58, box_projection=True, box_blend=0.20, normal_strength=0.38, roughness_mult=0.92,
        tint_rgba=(0.28, 0.33, 0.39, 1.0), coord_object=env_r,
    )
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    o_vec = MV.obj_vec(nt, env_r, (1.0, 1.0, 1.0))
    # Subtle vertical maritime salt-spray & rain weathering streaks along Z
    streak_vec = MV.obj_vec(nt, env_r, (1.6, 1.6, 0.22))
    streaks = _tex_noise(nt, streak_vec, 2.4, detail=6.0, rough=0.66, ntype="FBM")
    seam_w = nt.nodes.new("ShaderNodeTexWave")
    seam_w.wave_type, seam_w.bands_direction, seam_w.wave_profile = "BANDS", "Z", "SAW"
    seam_w.inputs["Scale"].default_value, seam_w.inputs["Distortion"].default_value = 0.85, 0.0
    nt.links.new(o_vec, seam_w.inputs["Vector"])
    seam_line = MV.map_range(nt, seam_w.outputs["Fac"], 0.94, 0.995, 0.0, 1.0, "SMOOTHSTEP")

    base_inp = bsdf.inputs["Base Color"]
    base_s = base_inp.links[0].from_socket if base_inp.is_linked else None
    for lk in list(base_inp.links):
        nt.links.remove(lk)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.35
    c_weath = MV.mix_n(nt, "RGBA", MV.map_range(nt, streaks, 0.42, 0.84, 0.0, 0.26, "SMOOTHSTEP"), (0.28, 0.33, 0.39, 1.0), (0.16, 0.20, 0.25, 1.0), a_sock=base_s)
    c_seam = MV.mix_n(nt, "RGBA", seam_line, (0.28, 0.33, 0.39, 1.0), (0.11, 0.13, 0.16, 1.0), a_sock=c_weath)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.10, 0.12, 0.15, 1.0), (0.28, 0.33, 0.39, 1.0), b_sock=c_seam), base_inp)

    for lk in list(bsdf.inputs["Roughness"].links):
        nt.links.remove(lk)
    nt.links.new(MV.map_range(nt, streaks, 0.15, 0.88, 0.34, 0.48, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    for lk in list(bsdf.inputs["Metallic"].links):
        nt.links.remove(lk)
    bsdf.inputs["Metallic"].default_value = 0.38
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, seam_line, bsdf, strength=0.22, distance=0.004, normal_in=n_in)
    MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.28), (("Specular Tint",), NAVAL_SPEC)))
    return mat


def build_warship_diamond_plate(env_r: Any) -> bpy.types.Material:
    """Dark warship steel diamond-plate deck (`Rough 0.35-0.50, Metallic 0.86`, raised alternating 45deg tread; ZERO tan office tiles!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Rail_CapBayFloor", principled=True)
    o_vec = MV.obj_vec(nt, env_r, (7.5, 7.5, 1.0))
    # Dual orthogonal 45-degree wave diamond tread pattern
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type, w1.bands_direction, w1.wave_profile = "BANDS", "DIAGONAL", "SIN"
    w1.inputs["Scale"].default_value, w1.inputs["Distortion"].default_value = 2.6, 0.0
    nt.links.new(o_vec, w1.inputs["Vector"])

    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Rotation"].default_value = (0.0, 0.0, 1.5707963)
    nt.links.new(o_vec, mp2.inputs["Vector"])
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type, w2.bands_direction, w2.wave_profile = "BANDS", "DIAGONAL", "SIN"
    w2.inputs["Scale"].default_value, w2.inputs["Distortion"].default_value = 2.6, 0.0
    nt.links.new(mp2.outputs["Vector"], w2.inputs["Vector"])

    tread = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"]), 0.42, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    scuff = _tex_noise(nt, MV.obj_vec(nt, env_r, (1.4, 1.4, 1.4)), 4.5, detail=6.0, rough=0.64)
    c_base = MV.mix_n(nt, "RGBA", MV.map_range(nt, scuff, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.058, 0.066, 0.078, 1.0), (0.105, 0.118, 0.135, 1.0))
    c_hi = MV.mix_n(nt, "RGBA", tread, (0.08, 0.09, 0.10, 1.0), (0.20, 0.22, 0.26, 1.0), a_sock=c_base)
    nt.links.new(c_hi, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", scuff, v1=0.65), MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=tread), v1=0.35)), 0.10, 0.90, 0.35, 0.50, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.86), (("Anisotropic",), 0.28), (("Specular Tint",), NAVAL_SPEC)))
    MV.add_bump(nt, tread, bsdf, strength=0.65, distance=0.0035)
    return mat


def build_hv_hazard_stripe(env_r: Any) -> bpy.types.Material:
    """US Navy diagonal 45-degree yellow/black High-Voltage warning stripe steel panel."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Rail_HVHazardStripe", principled=True)
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "DIAGONAL", "SAW"
    w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 3.8, 0.0
    nt.links.new(MV.obj_vec(nt, env_r, (2.2, 2.2, 2.2)), w.inputs["Vector"])
    stripe = MV.map_range(nt, w.outputs["Fac"], 0.46, 0.52, 0.0, 1.0, "LINEAR")
    nt.links.new(MV.mix_n(nt, "RGBA", stripe, (0.025, 0.026, 0.028, 1.0), (0.86, 0.58, 0.025, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.44), (("Metallic",), 0.18), (("Coat Weight", "Clearcoat"), 0.08)))
    return mat


def build_kv_gauge_face() -> bpy.types.Material:
    """Crisp industrial analog kV dial face (warm off-white matte dial with dark outer scale rim)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Rail_KVGaugeFace", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    r = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    ring = MV.map_range(nt, r, 0.036, 0.044, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", ring, (0.82, 0.80, 0.74, 1.0), (0.06, 0.07, 0.08, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.35), (("Metallic",), 0.0), (("Emission Strength",), 0.0)))
    return mat


def build_muzzle_scorch_collar(rail_r: Any) -> bpy.types.Material:
    """Dark weathered gunmetal muzzle collar with heavy carbon-soot scorch around the X=4.85m bore aperture."""
    mat = cc0.build_pbr_material(
        name="Mat_Rail_MuzzleDarkClamp", maps=_fetch_pbr(("ambientcg", "Metal009"), ("ambientcg", "Metal049A")),
        scale=1.25, box_projection=True, box_blend=0.25, normal_strength=0.45, roughness_mult=1.05,
        tint_rgba=(0.085, 0.095, 0.112, 1.0), coord_object=rail_r,
    )
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    o_vec = MV.obj_vec(nt, rail_r)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    # Scorch gradient strongest at muzzle face X=4.72..4.86 around bore center (Y=0, Z=2.10)
    dx = MV.map_range(nt, sep.outputs["X"], 4.62, 4.86, 0.0, 1.0, "SMOOTHSTEP")
    dz = MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=2.10)
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), MV.math_n(nt, "MULTIPLY", dz, dz)))
    jit = _tex_noise(nt, o_vec, 14.0, detail=5.5, rough=0.65)
    r_sc = MV.map_range(nt, MV.math_n(nt, "ADD", rad, MV.map_range(nt, jit, 0.0, 1.0, -0.05, 0.05)), 0.11, 0.44, 1.0, 0.0, "SMOOTHSTEP")
    scorch = MV.math_n(nt, "MULTIPLY", dx, r_sc, clamp=True)

    bc_inp, r_inp = bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]
    bc_s = bc_inp.links[0].from_socket if bc_inp.is_linked else None
    r_s = r_inp.links[0].from_socket if r_inp.is_linked else None
    nt.links.new(MV.mix_n(nt, "RGBA", scorch, (0.085, 0.095, 0.112, 1.0), (0.012, 0.011, 0.011, 1.0), a_sock=bc_s), bc_inp)
    nt.links.new(MV.mix_n(nt, "FLOAT", scorch, 0.36, 0.88, a_sock=r_s), r_inp)
    for lk in list(bsdf.inputs["Metallic"].links):
        nt.links.remove(lk)
    nt.links.new(MV.mix_n(nt, "FLOAT", scorch, 0.88, 0.15), bsdf.inputs["Metallic"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.34), (("Specular Tint",), NAVAL_SPEC)))
    return mat


def build_env_special_materials(env_r: Any, rail_r: Any) -> dict[str, bpy.types.Material]:
    """Assemble upgraded ocean, haze-grey warship steel, diamond-plate deck, HV hazard stripes, gauges & muzzle scorch."""
    return {
        "ocean_water_uv": build_ocean_water_uv(),
        "destroyer_hull_grey": build_destroyer_hull_steel(env_r),
        "cap_bay_floor": build_warship_diamond_plate(env_r),
        "hv_hazard_stripe": build_hv_hazard_stripe(env_r),
        "kv_gauge_face": build_kv_gauge_face(),
        "muzzle_dark_clamp": build_muzzle_scorch_collar(rail_r),
        "cap_led_cyan": MV._build_simple_glow("Mat_Rail_CapLEDCyan", (0.05, 0.72, 1.0, 1.0), "Cap_LED_Cyan", 2.8),
        "cap_led_amber": MV._build_simple_glow("Mat_Rail_CapLEDAmber", (1.0, 0.56, 0.04, 1.0), "Cap_LED_Amber", 2.6),
        "cap_led_red": MV._build_simple_glow("Mat_Rail_CapLEDRed", (1.0, 0.10, 0.04, 1.0), "Cap_LED_Red", 3.0),
    }
