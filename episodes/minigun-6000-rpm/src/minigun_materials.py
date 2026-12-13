"""minigun_materials.py — V19.3 Flat Parkerized Tripod Steel, Matte Olive Stamped Ammo Box, Dark Oiled CNC Bolts,
Amber-Gold Helical Cam Track & Charcoal AR500 Armor for `minigun-6000-rpm` (Blender 5.3.0 Cycles + AgX, <= 240 lines).
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import minigun_contract as C  # noqa: E402
import minigun_mat_vfx as mv  # noqa: E402

RGBA = mv.RGBA
VEC3 = mv.VEC3


def _pick_root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)


def _pointiness_wear(nt: Any, bsdf: Any, wear: RGBA, p0: float, p1: float, wmax: float) -> None:
    wfac = mv.mr_node(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], p0, p1, 0.0, wmax, "SMOOTHSTEP")
    sock = bsdf.inputs["Base Color"]; src: Any = tuple(sock.default_value)
    if sock.is_linked: src = sock.links[0].from_socket; nt.links.remove(sock.links[0])
    nt.links.new(mv.mix_rgba(nt, wfac, src, wear), sock)


def _build_parkerized_tripod_steel(hero_root: Any) -> bpy.types.Material:
    """Dark charcoal weathered parkerized steel (albedo ~0.032, Metallic 0.86, Roughness 0.38, ZERO diamond plate!)."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Tripod_Steel")
    obj_v = mv.tc_node(nt, hero_root).outputs["Object"]
    grit = mv.noise_node(nt, obj_v, 340.0, detail=8.0, rough=0.68).outputs["Fac"]
    smudge = mv.noise_node(nt, mv.map_vec(nt, obj_v, (6.0, 14.0, 14.0)), 8.5, detail=5.0, rough=0.58).outputs["Fac"]
    scratch = mv.noise_node(nt, mv.map_vec(nt, obj_v, (24.0, 180.0, 24.0)), 5.0, detail=6.0, rough=0.62).outputs["Fac"]
    blend = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", smudge, v1=0.62), mv.math_node(nt, "MULTIPLY", grit, v1=0.38), clamp=True)
    nt.links.new(mv.mix_rgba(nt, blend, (0.024, 0.026, 0.030, 1.0), (0.038, 0.041, 0.046, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.20, 0.22, 0.25, 1.0), 0.542, 0.605, 0.22)
    nt.links.new(mv.mr_node(nt, blend, 0.20, 0.80, 0.34, 0.43), bsdf.inputs["Roughness"])
    h = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", grit, v1=0.65), mv.math_node(nt, "MULTIPLY", scratch, v1=0.35), clamp=True)
    mv.bump_node(nt, h, bsdf, 0.065, 0.00018)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.86), (("Anisotropic",), 0.22), (("Coat Weight", "Clearcoat"), 0.03)))
    return mat


def _build_ammo_olive_steel(hero_root: Any) -> bpy.types.Material:
    """Flat matte olive-drab stamped steel (albedo (0.06, 0.075, 0.045), Met 0.25, Rough 0.52, ZERO diamond plate!)."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Ammo_Olive")
    obj_v = mv.tc_node(nt, hero_root).outputs["Object"]
    peel = mv.noise_node(nt, obj_v, 190.0, detail=7.0, rough=0.64).outputs["Fac"]
    scuff = mv.noise_node(nt, mv.map_vec(nt, obj_v, (10.0, 10.0, 16.0)), 7.5, detail=6.0, rough=0.60).outputs["Fac"]
    scratch = mv.noise_node(nt, mv.map_vec(nt, obj_v, (38.0, 220.0, 38.0)), 4.5, detail=7.0, rough=0.65).outputs["Fac"]
    var = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", scuff, v1=0.68), mv.math_node(nt, "MULTIPLY", peel, v1=0.32), clamp=True)
    nt.links.new(mv.mix_rgba(nt, var, (0.048, 0.062, 0.036, 1.0), (0.072, 0.088, 0.054, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.18, 0.20, 0.19, 1.0), 0.544, 0.608, 0.20)
    nt.links.new(mv.mr_node(nt, var, 0.20, 0.80, 0.47, 0.58), bsdf.inputs["Roughness"])
    h = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", peel, v1=0.58), mv.math_node(nt, "MULTIPLY", scratch, v1=0.42), clamp=True)
    mv.bump_node(nt, h, bsdf, 0.055, 0.00016)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.25), (("Anisotropic",), 0.10), (("Coat Weight", "Clearcoat"), 0.02)))
    return mat


def _build_ar500_armor_steel(hero_root: Any) -> bpy.types.Material:
    """Weathered matte charcoal-black AR500 armor (albedo 0.028, Met 0.78, Rough 0.46) + chipped-silver pockmarks."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_AR500_Steel")
    obj_v = mv.tc_node(nt, hero_root).outputs["Object"]
    scale_n = mv.noise_node(nt, obj_v, 28.0, detail=8.0, rough=0.68).outputs["Fac"]
    grain = mv.noise_node(nt, obj_v, 180.0, detail=6.0, rough=0.64).outputs["Fac"]
    base_dark = mv.mix_rgba(nt, scale_n, (0.020, 0.022, 0.026, 1.0), (0.034, 0.036, 0.040, 1.0))

    # Localized bullet-impact chipped-silver pockmarks strictly clustered around TARGET_IMPACT_POS
    dist = mv.vmath_node(nt, "DISTANCE", obj_v, v1=C.TARGET_IMPACT_POS)
    zone = mv.mr_node(nt, dist, 0.145, 0.018, 0.0, 1.0, "SMOOTHSTEP")
    wvec = mv.vmath_node(nt, "ADD", obj_v, mv.vmath_node(nt, "SCALE", mv.noise_node(nt, obj_v, 36.0, detail=4.0).outputs["Color"], scale=0.006))
    v_big = nt.nodes.new("ShaderNodeTexVoronoi"); v_big.feature = "F1"; v_big.inputs["Scale"].default_value = 42.0
    nt.links.new(wvec, v_big.inputs["Vector"])
    v_sml = nt.nodes.new("ShaderNodeTexVoronoi"); v_sml.feature = "F1"; v_sml.inputs["Scale"].default_value = 88.0
    nt.links.new(wvec, v_sml.inputs["Vector"])
    p1 = mv.mr_node(nt, v_big.outputs["Distance"], 0.30, 0.11, 0.0, 1.0, "SMOOTHSTEP")
    p2 = mv.mr_node(nt, v_sml.outputs["Distance"], 0.24, 0.09, 0.0, 0.72, "SMOOTHSTEP")
    pock = mv.math_node(nt, "MULTIPLY", mv.math_node(nt, "MAXIMUM", p1, p2, clamp=True), zone, clamp=True)

    nt.links.new(mv.mix_rgba(nt, pock, base_dark, (0.56, 0.60, 0.66, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.16, 0.18, 0.20, 1.0), 0.545, 0.610, 0.16)
    nt.links.new(mv.mix_f(nt, pock, 0.78, 0.96), bsdf.inputs["Metallic"])
    nt.links.new(mv.mix_f(nt, pock, 0.46, 0.20), bsdf.inputs["Roughness"])
    h_base = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", scale_n, v1=0.60), mv.math_node(nt, "MULTIPLY", grain, v1=0.40), clamp=True)
    h_tot = mv.math_node(nt, "SUBTRACT", h_base, mv.math_node(nt, "MULTIPLY", pock, v1=0.85), clamp=True)
    mv.bump_node(nt, h_tot, bsdf, 0.22, 0.00065)
    mv.set_bsdf(bsdf, ((("Anisotropic",), 0.18), (("Coat Weight", "Clearcoat"), 0.02)))
    return mat


def _build_gunmetal_steel(hero_root: Any) -> bpy.types.Material:
    """Aerospace CNC-machined dark parkerized gunmetal steel + brushed tool marks + crisp edge wear."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Gunmetal_Steel")
    obj_vec = mv.tc_node(nt, hero_root).outputs["Object"]
    brush = mv.noise_node(nt, mv.map_vec(nt, obj_vec, (14.0, 220.0, 220.0)), 4.0, detail=8.0, rough=0.62).outputs["Fac"]
    satin = mv.noise_node(nt, obj_vec, 48.0, detail=5.0, rough=0.55).outputs["Fac"]
    blend = mv.math_node(nt, "ADD", mv.math_node(nt, "MULTIPLY", brush, v1=0.65), mv.math_node(nt, "MULTIPLY", satin, v1=0.35), clamp=True)
    nt.links.new(mv.mix_rgba(nt, blend, (0.036, 0.040, 0.046, 1.0), (0.056, 0.062, 0.070, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.36, 0.40, 0.45, 1.0), 0.538, 0.598, 0.26)
    nt.links.new(mv.mr_node(nt, blend, 0.22, 0.78, 0.24, 0.36), bsdf.inputs["Roughness"])
    mv.bump_node(nt, brush, bsdf, 0.048, 0.00016)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.06)))
    return mat


def _build_barrel_thermals(roots: dict[str, Any] | None) -> dict[str, bpy.types.Material]:
    """6 dark parkerized fluted barrels (albedo 0.032..0.055) + deep cherry-red thermal glow STRICTLY on forward muzzle half."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Barrel_Thermal_0")
    hv = nt.nodes.new("ShaderNodeValue"); hv.name, hv.label, hv.outputs[0].default_value = "BarrelHeat", "BarrelHeat", 0.0
    hc = mv.mr_node(nt, hv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    obj_vec = mv.tc_node(nt, _pick_root(roots, "barrel_0", "rotor")).outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec, sep.inputs["Vector"])
    axial = mv.mr_node(nt, sep.outputs["X"], 0.30, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    grain = mv.noise_node(nt, mv.map_vec(nt, obj_vec, (6.0, 220.0, 220.0)), 4.2, detail=7.0).outputs["Fac"]
    eff_heat = mv.math_node(nt, "MULTIPLY", hc, axial, clamp=True)

    dark_steel = mv.mix_rgba(nt, grain, (0.030, 0.033, 0.038, 1.0), (0.048, 0.052, 0.058, 1.0))
    hot_tint = mv.mix_rgba(nt, mv.mr_node(nt, eff_heat, 0.35, 1.0, 0.0, 0.45, "SMOOTHSTEP"), dark_steel, (0.068, 0.022, 0.016, 1.0))
    nt.links.new(hot_tint, bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.30, 0.34, 0.40, 1.0), 0.536, 0.594, 0.18)
    nt.links.new(mv.mr_node(nt, grain, 0.20, 0.80, 0.28, 0.38), bsdf.inputs["Roughness"])
    mv.bump_node(nt, grain, bsdf, 0.055, 0.00018)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.46), (("Coat Weight", "Clearcoat"), 0.05)))

    ecol = mv.ramp_node(nt, eff_heat, (
        (0.00, (0.0, 0.0, 0.0, 1.0)), (0.32, (0.20, 0.004, 0.001, 1.0)),
        (0.64, (0.62, 0.018, 0.002, 1.0)), (0.88, (0.92, 0.040, 0.003, 1.0)), (1.00, (1.00, 0.062, 0.004, 1.0)),
    ))
    nt.links.new(ecol, bsdf.inputs["Emission Color"])
    hpow = mv.math_node(nt, "POWER", mv.mr_node(nt, eff_heat, 0.24, 1.0, 0.0, 1.0, "SMOOTHSTEP"), v1=2.1, clamp=True)
    nt.links.new(mv.math_node(nt, "MULTIPLY", mv.math_node(nt, "MULTIPLY", hpow, mv.mr_node(nt, grain, 0.15, 0.85, 0.88, 1.12)), v1=2.6), bsdf.inputs["Emission Strength"])

    out: dict[str, bpy.types.Material] = {"barrel_thermal_0": mat}
    for i in range(1, C.BARREL_COUNT):
        mname = f"Mat_M134_Barrel_Thermal_{i}"
        if (old := bpy.data.materials.get(mname)) is not None: bpy.data.materials.remove(old, do_unlink=True)
        dup = mat.copy(); dup.name = mname; out[f"barrel_thermal_{i}"] = dup
    return out


def _build_bolt_steels(hero_root: Any) -> dict[str, bpy.types.Material]:
    """6 oiled dark gunmetal CNC steel bolts (albedo 0.085, Metallic 0.90, Roughness 0.24) so brass cartridges pop!"""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Bolt_Steel_0")
    pv = nt.nodes.new("ShaderNodeValue"); pv.name, pv.label, pv.outputs[0].default_value = "BoltPulse", "BoltPulse", 0.0
    pc = mv.mr_node(nt, pv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    g = mv.noise_node(nt, mv.map_vec(nt, mv.tc_node(nt, hero_root).outputs["Object"], (18.0, 240.0, 240.0)), 4.5, detail=8.0, rough=0.60).outputs["Fac"]
    nt.links.new(mv.mix_rgba(nt, g, (0.068, 0.073, 0.082, 1.0), (0.098, 0.104, 0.114, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.28, 0.31, 0.36, 1.0), 0.550, 0.618, 0.14)
    nt.links.new(mv.mr_node(nt, g, 0.20, 0.80, 0.21, 0.27), bsdf.inputs["Roughness"])
    mv.bump_node(nt, g, bsdf, 0.042, 0.00014)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.44), (("Coat Weight", "Clearcoat"), 0.14),
                       (("Coat Roughness", "Clearcoat Roughness"), 0.12), (("Emission Color", "Emission"), (1.0, 0.48, 0.04, 1.0))))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    rim = mv.math_node(nt, "MULTIPLY", mv.math_node(nt, "POWER", lw.outputs["Facing"], v1=2.6, clamp=True), v1=0.22)
    nt.links.new(mv.math_node(nt, "MULTIPLY", pc, rim), bsdf.inputs["Emission Strength"])

    out: dict[str, bpy.types.Material] = {"bolt_chrome_0": mat}
    for i in range(1, C.BARREL_COUNT):
        mname = f"Mat_M134_Bolt_Steel_{i}"
        if (old := bpy.data.materials.get(mname)) is not None: bpy.data.materials.remove(old, do_unlink=True)
        dup = mat.copy(); dup.name = mname; out[f"bolt_chrome_{i}"] = dup
    return out


def _build_cam_groove_floor(hero_root: Any) -> bpy.types.Material:
    """Recessed dark bronze-steel cam channel bed with subtle warm amber-gold `@zackdfilms` diegetic trace."""
    mat, nt, bsdf, _ = mv.new_mat("Mat_M134_Cam_Groove_Floor")
    g = mv.noise_node(nt, mv.map_vec(nt, mv.tc_node(nt, hero_root).outputs["Object"], (16.0, 240.0, 240.0)), 4.5, detail=7.0).outputs["Fac"]
    nt.links.new(mv.mix_rgba(nt, g, (0.085, 0.048, 0.012, 1.0), (0.145, 0.085, 0.020, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mv.mr_node(nt, g, 0.20, 0.80, 0.22, 0.30), bsdf.inputs["Roughness"])
    mv.bump_node(nt, g, bsdf, 0.040, 0.00012)
    mv.set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.42), (("Coat Weight", "Clearcoat"), 0.14),
                       (("Emission Color", "Emission"), (1.0, 0.48, 0.035, 1.0)), (("Emission Strength",), 0.85)))
    return mat


def _build_metal(name: str, coord: Any, col: RGBA, met: float, r0: float, r1: float, aniso: float, coat: float,
                 cr: float, brush: VEC3, nsc: float, bstr: float, bdist: float, wear: RGBA | None = None, em: float = 0.0) -> bpy.types.Material:
    mat, nt, bsdf, _ = mv.new_mat(name)
    g = mv.noise_node(nt, mv.map_vec(nt, mv.tc_node(nt, coord).outputs["Object"], brush), nsc, detail=7.0).outputs["Fac"]
    mv.set_bsdf(bsdf, ((("Base Color",), col), (("Metallic",), met), (("Anisotropic",), aniso),
                       (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), cr)))
    nt.links.new(mv.mr_node(nt, g, 0.2, 0.8, r0, r1), bsdf.inputs["Roughness"])
    if wear is not None: _pointiness_wear(nt, bsdf, wear, 0.538, 0.598, 0.22)
    if em > 0.0: mv.set_bsdf(bsdf, ((("Emission Color", "Emission"), col), (("Emission Strength",), em)))
    mv.bump_node(nt, g, bsdf, bstr, bdist)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Cycles + AgX flat weathered military steels, oiled CNC bolts, amber cam groove & charcoal AR500."""
    hero = _pick_root(local_roots, "hero", "minigun") or next((v for v in (local_roots or {}).values() if v is not None), None)
    specs: dict[str, tuple[Any, ...]] = {
        "bolt_chrome": ("Mat_M134_Hardware_Steel", None, (0.16, 0.18, 0.21, 1.0), 0.90, 0.240, 0.320, 0.40, 0.06, 0.16, (18.0, 220.0, 220.0), 4.0, 0.036, 0.00012, (0.36, 0.39, 0.44, 1.0), 0.0),
        "housing_interior_dark": ("Mat_M134_Housing_Interior", hero, (0.007, 0.008, 0.011, 1.0), 0.82, 0.400, 0.520, 0.38, 0.04, 0.26, (16.0, 260.0, 260.0), 4.5, 0.045, 0.00014, (0.06, 0.07, 0.09, 1.0), 0.0),
        "cut_section_steel": ("Mat_M134_CutSection_Steel", hero, (0.44, 0.48, 0.54, 1.0), 0.94, 0.200, 0.280, 0.48, 0.10, 0.12, (180.0, 180.0, 28.0), 5.0, 0.042, 0.00012, (0.72, 0.76, 0.82, 1.0), 0.0),
        "cam_track_gold": ("Mat_M134_Cam_Track_Gold", hero, (1.00, 0.56, 0.06, 1.0), 0.94, 0.140, 0.200, 0.48, 0.24, 0.08, (14.0, 220.0, 220.0), 4.0, 0.030, 0.00010, (1.00, 0.84, 0.28, 1.0), 2.10),
        "cam_roller_gold": ("Mat_M134_Cam_Roller_Gold", None, (1.00, 0.66, 0.10, 1.0), 0.96, 0.130, 0.190, 0.45, 0.25, 0.08, (18.0, 220.0, 220.0), 3.6, 0.025, 0.00008, (1.00, 0.90, 0.40, 1.0), 0.85),
        "brass_casing": ("Mat_M134_Brass_Casing", None, (0.96, 0.74, 0.22, 1.0), 0.98, 0.095, 0.145, 0.26, 0.32, 0.06, (640.0, 14.0, 14.0), 2.8, 0.018, 0.00006, None, 0.0),
        "copper_bullet": ("Mat_M134_Copper_Bullet", None, (0.90, 0.44, 0.16, 1.0), 0.97, 0.115, 0.165, 0.28, 0.28, 0.06, (16.0, 240.0, 240.0), 3.2, 0.016, 0.00005, None, 0.0),
        "copper_coil": ("Mat_M134_Copper_Coil", hero, (0.88, 0.36, 0.11, 1.0), 0.97, 0.150, 0.220, 0.40, 0.16, 0.09, (220.0, 18.0, 18.0), 5.0, 0.080, 0.00018, None, 0.0),
        "gear_steel": ("Mat_M134_Gear_Steel", hero, (0.36, 0.34, 0.31, 1.0), 0.94, 0.200, 0.280, 0.46, 0.10, 0.12, (24.0, 180.0, 180.0), 4.2, 0.044, 0.00014, (0.60, 0.58, 0.56, 1.0), 0.0),
        "motor_black": ("Mat_M134_Motor_Black", hero, (0.018, 0.020, 0.024, 1.0), 0.52, 0.400, 0.520, 0.12, 0.05, 0.30, (1.0, 1.0, 1.0), 360.0, 0.085, 0.00024, (0.14, 0.15, 0.17, 1.0), 0.0),
        "anodized_plate": ("Mat_M134_Anodized_Plate", hero, (0.010, 0.011, 0.014, 1.0), 0.34, 0.460, 0.560, 0.18, 0.04, 0.28, (18.0, 240.0, 240.0), 3.6, 0.025, 0.00008, (0.12, 0.13, 0.16, 1.0), 0.0),
        "brand_white": ("Mat_M134_Brand_White", hero, (0.94, 0.95, 0.96, 1.0), 0.12, 0.280, 0.360, 0.05, 0.06, 0.20, (1.0, 1.0, 1.0), 600.0, 0.015, 0.00004, None, 0.42),
    }
    mats: dict[str, Any] = {
        "gunmetal_steel": _build_gunmetal_steel(hero),
        "tripod_steel": _build_parkerized_tripod_steel(hero),
        "ammo_olive": _build_ammo_olive_steel(hero),
        "ar500_steel": _build_ar500_armor_steel(hero),
        "cam_groove_floor": _build_cam_groove_floor(hero),
    }
    mats.update(mv.build_vfx_materials(hero))
    mats.update({k: _build_metal(*s) for k, s in specs.items()})
    mats.update(_build_bolt_steels(hero))
    mats.update(_build_barrel_thermals(local_roots))
    return mats
