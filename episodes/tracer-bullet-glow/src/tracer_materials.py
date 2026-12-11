"""tracer_materials.py — Episode #9 Hard-Surface Gunmetal, Copper/Brass, Smokeless Powder & Coarse Military Burlap (<= 320 lines).

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
100% local-space `TexCoord.Object`, ZERO `ShaderNodeTexVoronoi` on fire/plasma, merges `tracer_mat_vfx`.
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

import cc0_assets as cc0  # noqa: E402
import tracer_mat_vfx as _vfx_mats  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _pick_root(local_roots: dict[str, Any] | None, *keys: str, fallback_any: bool = True) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None) if fallback_any else None


def _new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
    return ns


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def _add_bump(nt: Any, height: Any, bsdf: Any, strength: float, distance: float, prev_norm: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height, bp.inputs["Height"])
    if prev_norm is not None:
        nt.links.new(prev_norm, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def _build_midnight_barrel_steel(hero: Any) -> bpy.types.Material:
    """Deep anodized dark Parkerized gunmetal with CNC lathe rings + crisp `Pointiness` edge sheen."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Midnight_Barrel_Steel")
    lathe = _noise(nt, _obj_vec(nt, hero, (460.0, 14.0, 14.0)), 2.8, detail=7.0, rough=0.58).outputs["Fac"]
    grain = _noise(nt, _obj_vec(nt, hero), 310.0, detail=8.0, rough=0.66).outputs["Fac"]
    blotch = _noise(nt, _obj_vec(nt, hero), 28.0, detail=4.0, rough=0.52).outputs["Fac"]
    micro = _mix(nt, "FLOAT", 0.48, 0.0, 0.0, a_sock=lathe, b_sock=grain)
    base_col = _mix(nt, "RGBA", blotch, (0.014, 0.017, 0.022, 1.0), (0.028, 0.032, 0.040, 1.0))
    base_rough = _map_range(nt, micro, 0.20, 0.80, 0.23, 0.36)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = _noise(nt, _obj_vec(nt, hero), 190.0, detail=7.0, rough=0.60).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.516, 0.575, 0.0, 1.0, "SMOOTHSTEP"),
                 _map_range(nt, chip, 0.30, 0.84, 0.16, 0.54), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.02, 0.024, 0.03, 1.0), (0.36, 0.40, 0.48, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.28, 0.17, a_sock=base_rough), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.93), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.10), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    _add_bump(nt, micro, bsdf, 0.085, 0.00018)
    return mat


def _build_cutaway_section_steel(hero: Any) -> bpy.types.Material:
    """Dark CNC-milled cutaway cross-section steel (contrasts cleanly against fluted barrel & brass)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Cutaway_Section_Steel")
    mill = _noise(nt, _obj_vec(nt, hero, (220.0, 650.0, 650.0)), 3.2, detail=6.0, rough=0.58).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 2, 0.018
    col_var = _mix(nt, "RGBA", mill, (0.030, 0.035, 0.044, 1.0), (0.056, 0.064, 0.078, 1.0))
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, ao.outputs["AO"], 0.25, 1.0, 0.35, 1.0), (0.008, 0.010, 0.014, 1.0), (0.04, 0.045, 0.055, 1.0), b_sock=col_var), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, mill, 0.20, 0.80, 0.26, 0.36), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.56), (("Coat Weight", "Clearcoat"), 0.06)))
    _add_bump(nt, mill, bsdf, 0.065, 0.00012)
    return mat


def _build_machined_metal(
    name: str, root: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float,
    aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float, bump_d: float = 0.00009,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    grain = _noise(nt, _obj_vec(nt, root, brush), 3.0, detail=7.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso),
                     (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, bump_d)
    return mat


def _build_smokeless_powder(hero: Any) -> bpy.types.Material:
    """Graphite-coated extruded cylindrical smokeless gunpowder granules packed inside cutaway brass casing."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Smokeless_Powder")
    g1 = _noise(nt, _obj_vec(nt, hero), 850.0, detail=8.0, rough=0.72).outputs["Fac"]
    g2 = _noise(nt, _obj_vec(nt, hero), 1900.0, detail=6.0, rough=0.68).outputs["Fac"]
    gran = _mix(nt, "FLOAT", 0.45, 0.0, 0.0, a_sock=g1, b_sock=g2)
    nt.links.new(_mix(nt, "RGBA", gran, (0.014, 0.015, 0.018, 1.0), (0.048, 0.050, 0.056, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, gran, 0.20, 0.80, 0.28, 0.48), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.36), (("Specular IOR Level", "Specular"), 0.55)))
    _add_bump(nt, gran, bsdf, 0.45, 0.00035)
    return mat


def _build_crimson_tip_paint(root: Any) -> bpy.types.Material:
    """Signature M17 deep satin military crimson ballistic ogive tip paint."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Crimson_Tip_Paint")
    stipple = _noise(nt, _obj_vec(nt, root), 560.0, detail=6.0, rough=0.60).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.72, 0.018, 0.018, 1.0)), (("Metallic",), 0.05),
                     (("Specular IOR Level", "Specular"), 0.54), (("Coat Weight", "Clearcoat"), 0.45), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    nt.links.new(_map_range(nt, stipple, 0.20, 0.80, 0.20, 0.28), bsdf.inputs["Roughness"])
    _add_bump(nt, stipple, bsdf, 0.032, 0.00007)
    return mat


def _build_chemical_charge(
    name: str, root: Any, val_name: str, base_lo: RGBA, base_hi: RGBA, r_lo: float, r_hi: float,
    bump_s: float, em_lo: RGBA, em_hi: RGBA, peak_strength: float,
) -> bpy.types.Material:
    """Pressed pyrotechnic compound with named `ShaderNodeValue` (`0..1`) driving incandescent glow."""
    mat, nt, bsdf, _ = _new_mat(name)
    coarse = _noise(nt, _obj_vec(nt, root), 420.0, detail=8.0, rough=0.74).outputs["Fac"]
    fine = _noise(nt, _obj_vec(nt, root), 1200.0, detail=6.0, rough=0.70).outputs["Fac"]
    gran = _mix(nt, "FLOAT", 0.44, 0.0, 0.0, a_sock=coarse, b_sock=fine)
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.label, gv.outputs[0].default_value = val_name, val_name, 0.0
    glow = _map_range(nt, gv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    nt.links.new(_mix(nt, "RGBA", gran, base_lo, base_hi), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, gran, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.08), (("Specular IOR Level", "Specular"), 0.34)))
    hot_t = _math(nt, "MULTIPLY", _math(nt, "POWER", glow, v1=1.35, clamp=True), _map_range(nt, gran, 0.22, 0.82, 0.60, 1.15), clamp=True)
    nt.links.new(_mix(nt, "RGBA", hot_t, em_lo, em_hi), bsdf.inputs["Emission Color"])
    em_mod = _math(nt, "MULTIPLY", glow, _map_range(nt, gran, 0.20, 0.80, 0.82, 1.18))
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=peak_strength), bsdf.inputs["Emission Strength"])
    _add_bump(nt, gran, bsdf, bump_s, 0.00028)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp laser-etched titanium-white stencil (`Emission 0.34`, zero bloom blur) for `GOYAL S MO TRACER`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Brand_White")
    n = _noise(nt, _obj_vec(nt, hero), 780.0, detail=5.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.98, 1.0)), (("Metallic",), 0.18), (("Roughness",), 0.28),
                     (("Emission Color", "Emission"), (0.94, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.34)))
    _add_bump(nt, n, bsdf, 0.018, 0.00004)
    return mat


def build_burlap_sandbag_mat(coord_obj: Any = None) -> bpy.types.Material:
    """Dark olive-drab / khaki coarse woven military burlap (box-projected 2K `hessian_230` PBR + jute fuzz + AO dirt creases)."""
    mat, nt, bsdf, _ = _new_mat("Mat_BG_Military_Burlap")
    vec = _obj_vec(nt, None)  # Local Object coordinates per sandbag
    jute_coarse = _noise(nt, vec, 115.0, detail=8.0, rough=0.76).outputs["Fac"]
    jute_fine = _noise(nt, vec, 420.0, detail=8.0, rough=0.80).outputs["Fac"]
    grime = _noise(nt, vec, 9.5, detail=5.0, rough=0.66).outputs["Fac"]
    bump_h = _mix(nt, "FLOAT", 0.45, 0.0, 0.0, a_sock=jute_coarse, b_sock=jute_fine)

    # Box-projected Poly Haven 2K hessian_230 coarse woven burlap (Scale 15.0 = authentic 1-2mm jute threads on ALL faces!)
    ph_col_sock, ph_norm_sock = None, None
    try:
        maps = cc0.fetch_polyhaven_pbr("hessian_230", res="2k")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (15.0, 15.0, 15.0)
        nt.links.new(vec, mp.inputs["Vector"])
        if maps.get("diff"):
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image, tx.projection, tx.projection_blend = bpy.data.images.load(str(maps["diff"]), check_existing=True), "BOX", 0.30
            nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
            ph_col_sock = tx.outputs["Color"]
        if maps.get("nor_gl"):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image, tn.projection, tn.projection_blend = bpy.data.images.load(str(maps["nor_gl"]), check_existing=True), "BOX", 0.30
            tn.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 1.35
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            ph_norm_sock = nm.outputs["Normal"]
    except Exception:  # noqa: BLE001
        pass

    # Olive-drab & weathered military khaki burlap color + AO deep crease/soil darkening (ZERO smooth grey or stripes!)
    yarn = _mix(nt, "RGBA", jute_coarse, (0.018, 0.020, 0.011, 1.0), (0.056, 0.052, 0.028, 1.0))
    if ph_col_sock is not None:
        # Multiply real photographic hessian weave albedo by dark military olive-khaki tint
        mx_t = nt.nodes.new("ShaderNodeMix")
        mx_t.data_type, mx_t.blend_type, mx_t.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(ph_col_sock, mx_t.inputs[6])
        mx_t.inputs[7].default_value = (0.115, 0.108, 0.060, 1.0)
        yarn = _mix(nt, "RGBA", 0.78, (0.04, 0.04, 0.02, 1.0), (0.04, 0.04, 0.02, 1.0), a_sock=yarn, b_sock=mx_t.outputs[2])
    soiled = _mix(nt, "RGBA", _map_range(nt, grime, 0.24, 0.78, 0.0, 0.58), (0.0, 0.0, 0.0, 1.0), (0.010, 0.010, 0.006, 1.0), a_sock=yarn)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 2, 0.14
    ao_fac = _map_range(nt, ao.outputs["AO"], 0.18, 0.96, 0.14, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", ao_fac, (0.004, 0.005, 0.003, 1.0), (0.05, 0.05, 0.03, 1.0), b_sock=soiled), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, bump_h, 0.15, 0.85, 0.87, 0.96), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12),
                     (("Sheen Weight",), 0.45), (("Sheen Roughness",), 0.82)))
    if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"], "default_value"):
        st = bsdf.inputs["Sheen Tint"].default_value
        bsdf.inputs["Sheen Tint"].default_value = (0.24, 0.22, 0.12, 1.0) if hasattr(st, "__len__") else 0.35
    _add_bump(nt, bump_h, bsdf, 0.42, 0.0022, prev_norm=ph_norm_sock)
    del coord_obj
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated nocturnal PBR, coarse burlap, gunmetal, cartridge & blazing crimson VFX materials."""
    hero = _pick_root(local_roots, "hero", "rifle", "barrel")
    bullet_root = _pick_root(local_roots, "bullet", fallback_any=False)
    flare_root = _pick_root(local_roots, "flare", "bullet", fallback_any=False)
    mats: dict[str, Any] = {
        "midnight_barrel_steel": _build_midnight_barrel_steel(hero),
        "cutaway_section_steel": _build_cutaway_section_steel(hero),
        "bore_chrome_steel": _build_machined_metal("Mat_Tracer_Bore_Chrome", hero, (0.26, 0.29, 0.34, 1.0), 0.96, 0.16, 0.24, 0.58, 0.14, 0.12, (20.0, 260.0, 260.0), 0.045),
        "copper_jacket": _build_machined_metal("Mat_Tracer_Copper_Jacket", bullet_root, (0.88, 0.36, 0.12, 1.0), 0.99, 0.11, 0.16, 0.42, 0.36, 0.04, (14.0, 280.0, 280.0), 0.028),
        "crimson_tip_paint": _build_crimson_tip_paint(bullet_root),
        "lead_steel_core": _build_machined_metal("Mat_Tracer_Lead_Steel_Core", bullet_root, (0.20, 0.22, 0.26, 1.0), 0.89, 0.30, 0.37, 0.28, 0.05, 0.24, (180.0, 45.0, 45.0), 0.068, 0.00014),
        "smokeless_powder": _build_smokeless_powder(hero),
        "sub_igniter_pellet": _build_chemical_charge(
            "Mat_Tracer_Sub_Igniter_Pellet", bullet_root, "IgniterGlow", (0.44, 0.34, 0.18, 1.0), (0.62, 0.48, 0.28, 1.0),
            0.70, 0.80, 0.34, (1.0, 0.42, 0.04, 1.0), (1.0, 0.92, 0.76, 1.0), 18.0,
        ),
        "strontium_charge": _build_chemical_charge(
            "Mat_Tracer_Strontium_Charge", bullet_root, "StrontiumGlow", (0.34, 0.09, 0.09, 1.0), (0.52, 0.14, 0.13, 1.0),
            0.74, 0.84, 0.44, (1.0, 0.04, 0.015, 1.0), (1.0, 0.94, 0.88, 1.0), 42.0,
        ),
        "brass_casing": _build_machined_metal("Mat_Tracer_Brass_Casing", None, (0.95, 0.72, 0.22, 1.0), 0.99, 0.085, 0.125, 0.24, 0.48, 0.03, (600.0, 14.0, 14.0), 0.018, 0.00005),
        "brand_white": _build_brand_white(hero),
        "burlap_sandbag": build_burlap_sandbag_mat(hero),
    }
    mats.update(_vfx_mats.build_vfx_materials(hero, flare_root))
    return mats
