"""ak47_materials.py — V19 AgX Photoreal PBR, Sapphire X-Ray Glass & True Volumetric Gas/Plasma
for Episode #1 `ak47-mud-piston` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Exact Blender 5.3 `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
All volumetric shaders use 2-stage domain-warped 3D `Noise` (ZERO Voronoi) bound to `local_roots["hero"]`.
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

import ak47_contract as C  # noqa: E402
import ak47_mat_vfx as MV  # noqa: E402
import cc0_assets as cc0  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None)

def _new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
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

def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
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

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _calibrate_socket(nt: Any, sock: Any, lo: float, hi: float, default: float) -> None:
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.remove(sock.links[0])
        nt.links.new(_map_range(nt, src, 0.0, 1.0, lo, hi), sock)
    else:
        sock.default_value = default

def _try_polyhaven_pbr(name: str, pbr_id: str, scale: float, normal_str: float, tint_rgba: RGBA, coord_obj: Any) -> tuple[Any, Any, Any] | None:
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        if maps:
            old = bpy.data.materials.get(name)
            if old is not None and old.users == 0:
                bpy.data.materials.remove(old)
            mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=normal_str, roughness_mult=1.0, tint_rgba=tint_rgba, coord_object=coord_obj)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                return mat, mat.node_tree, bsdf
    except Exception as exc:  # noqa: BLE001
        print(f"[ak47_materials] Poly Haven '{pbr_id}' offline fallback: {exc}", flush=True)
    return None


# ── Hard-Surface, Wood, Mud & Stencil PBR Materials ──────────────────────────

def _build_receiver_steel(hero: Any) -> bpy.types.Material:
    """Authentic stamped parkerized Russian gunmetal steel (ZERO diamond tread-plate, ZERO Voronoi)."""
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Receiver_Steel", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero), 180.0, detail=9.0, rough=0.65).outputs["Fac"]
    brush = _noise(nt, _obj_vec(nt, hero, (2.2, 48.0, 48.0)), 4.5, detail=6.0, rough=0.55).outputs["Fac"]
    oil = _noise(nt, _obj_vec(nt, hero, (6.0, 2.0, 14.0)), 3.2, detail=5.0, rough=0.60, dist=0.5).outputs["Fac"]
    surf = _mix(nt, "FLOAT", oil, 0.0, 1.0, a_sock=grain)
    base_col = _mix(nt, "RGBA", surf, (0.040, 0.043, 0.049, 1.0), (0.070, 0.073, 0.080, 1.0))
    base_r = _map_range(nt, _mix(nt, "FLOAT", brush, 0.0, 1.0, a_sock=oil), 0.18, 0.82, 0.28, 0.40)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, hero), 165.0, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.510, 0.565, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.28, 0.82, 0.20, 0.58), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.055, 0.058, 0.064, 1.0), (0.56, 0.59, 0.64, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.34, 0.18, a_sock=base_r), bsdf.inputs["Roughness"])
    _add_bump(nt, _mix(nt, "FLOAT", _map_range(nt, brush, 0.0, 1.0, 0.0, 0.28), 0.0, 1.0, a_sock=grain), bsdf, 0.14, 0.00022)
    _set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.34), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    return mat


def _build_walnut_wood(hero: Any) -> bpy.types.Material:
    """Rich lacquered Russian reddish-brown laminated birch/walnut stock & grip via Poly Haven 2K `wood_plank_wall`."""
    res = _try_polyhaven_pbr("Mat_AK47_Walnut_Wood", C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), 4.5, 0.38, (0.72, 0.25, 0.09, 1.0), hero)
    if res is not None:
        mat, nt, bsdf = res
        _calibrate_socket(nt, bsdf.inputs["Roughness"], 0.28, 0.40, 0.34)
        _set_bsdf(bsdf, ((("Metallic",), 0.0),))
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_AK47_Walnut_Wood", principled=True)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type, w.bands_direction, w.inputs["Scale"].default_value = "BANDS", "Z", 18.0
        w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = 5.5, 6.0
        nt.links.new(_obj_vec(nt, hero, (1.2, 5.0, 5.0)), w.inputs["Vector"])
        nt.links.new(_mix(nt, "RGBA", w.outputs["Fac"], (0.16, 0.048, 0.016, 1.0), (0.34, 0.115, 0.038, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, w.outputs["Fac"], 0.15, 0.85, 0.28, 0.40), bsdf.inputs["Roughness"])
        _add_bump(nt, w.outputs["Fac"], bsdf, 0.10, 0.00035)
    _set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.25), (("Coat Roughness", "Clearcoat Roughness"), 0.14), (("Specular IOR Level", "Specular"), 0.52)))
    return mat


def _build_wet_mud() -> bpy.types.Material:
    """Photoreal multi-scale gritty wet trench mud: dark grey-brown soil, sand/gravel bump, variable 0.22..0.86 rough."""
    res = _try_polyhaven_pbr("Mat_AK47_Wet_Mud", C.ASSET_IDS.get("pbr_mud", "brown_mud_leaves_01"), 95.0, 0.55, (0.38, 0.32, 0.25, 1.0), None)
    if res is not None:
        mat, nt, bsdf = res
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_AK47_Wet_Mud", principled=True)

    vec = _obj_vec(nt, None)
    n_patch = _noise(nt, vec, 26.0, detail=7.0, rough=0.66, dist=0.25).outputs["Fac"]
    n_med = _noise(nt, vec, 120.0, detail=10.0, rough=0.74, dist=0.18).outputs["Fac"]
    n_fine = _noise(nt, vec, 480.0, detail=12.0, rough=0.78).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 260.0
    nt.links.new(vec, vor.inputs["Vector"])
    sand = vor.outputs["Distance"]

    # Variable wet-sludge pockets vs matte dry-crust soil (ZERO uniform glossy chocolate coat)
    wet_raw = _map_range(nt, n_patch, 0.38, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    wet_mask = _math(nt, "MULTIPLY", wet_raw, _map_range(nt, sand, 0.10, 0.75, 0.45, 1.0), clamp=True)

    # Deep dark earthy grey-brown trench humus + wet dark sludge + fine mineral sand grit flecks
    soil_a = _mix(nt, "RGBA", n_med, (0.015, 0.012, 0.009, 1.0), (0.038, 0.029, 0.020, 1.0))
    soil_b = _mix(nt, "RGBA", _map_range(nt, sand, 0.58, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (0.028, 0.021, 0.015, 1.0), (0.066, 0.052, 0.038, 1.0), a_sock=soil_a)
    mud_col = _mix(nt, "RGBA", wet_mask, (0.028, 0.021, 0.015, 1.0), (0.009, 0.007, 0.005, 1.0), a_sock=soil_b)
    if bsdf.inputs["Base Color"].is_linked:
        pbr_col = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        mx_col = nt.nodes.new("ShaderNodeMix")
        mx_col.data_type = "RGBA"
        mx_col.inputs[0].default_value = 0.82
        nt.links.new(pbr_col, mx_col.inputs[6])
        nt.links.new(mud_col, mx_col.inputs[7])
        nt.links.new(mx_col.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mud_col, bsdf.inputs["Base Color"])

    if bsdf.inputs["Roughness"].is_linked:
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
    nt.links.new(_mix(nt, "FLOAT", wet_mask, 0.88, 0.24), bsdf.inputs["Roughness"])

    # High-frequency gravel/sand multi-scale bump chained over any PBR normal
    grit_h = _mix(nt, "FLOAT", _map_range(nt, n_fine, 0.0, 1.0, 0.25, 0.65), 0.0, 1.0, a_sock=n_med)
    h_tot = _mix(nt, "FLOAT", _map_range(nt, sand, 0.0, 1.0, 0.0, 0.48), 0.0, 1.0, a_sock=grit_h)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.92, 0.0024
    nt.links.new(h_tot, bp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(prev_n, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.32), (("Coat Roughness", "Clearcoat Roughness"), 0.18), (("Coat IOR",), 1.333)))
    coat_sock = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if coat_sock is not None:
        nt.links.new(_mix(nt, "FLOAT", wet_mask, 0.0, 0.30), coat_sock)
    return mat


def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00012)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.95, 0.96, 0.99, 1.0)), (("Metallic",), 0.12), (("Roughness",), 0.26), (("Emission Color", "Emission"), (0.96, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.44)))
    _add_bump(nt, n, bsdf, 0.02, 0.00005)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 14 AgX-calibrated surface, photoreal gritty mud, spark & volumetric materials."""
    hero = _pick_hero_root(local_roots)
    mats = {
        "receiver_steel": _build_receiver_steel(hero),
        "walnut_wood": _build_walnut_wood(hero),
        "piston_chrome": _build_machined_metal("Mat_AK47_Piston_Chrome", (0.82, 0.85, 0.90, 1.0), 0.98, 0.10, 0.16, 0.55, 0.20, 0.07, (10.0, 260.0, 260.0), 0.04),
        "brass_casing": _build_machined_metal("Mat_AK47_Brass_Casing", (0.98, 0.76, 0.22, 1.0), 0.99, 0.08, 0.12, 0.18, 0.58, 0.03, (480.0, 16.0, 16.0), 0.015),
        "copper_bullet": _build_machined_metal("Mat_AK47_Copper_Bullet", (0.92, 0.45, 0.18, 1.0), 0.98, 0.11, 0.17, 0.28, 0.38, 0.04, (14.0, 220.0, 220.0), 0.018),
        "wet_mud": _build_wet_mud(),
        "spring_steel": _build_machined_metal("Mat_AK47_Spring_Steel", (0.30, 0.34, 0.42, 1.0), 0.96, 0.18, 0.26, 0.36, 0.15, 0.12, (16.0, 200.0, 200.0), 0.035),
        "brand_white": _build_brand_white(hero),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
