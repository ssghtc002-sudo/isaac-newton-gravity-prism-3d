"""pan_materials.py — V4 Cinema 2K PBR Materials (Dark Cast Iron, Graphite Cut Face, Cast-In Brand, Smooth Rifled Copper) (<= 270 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import pan_mat_vfx  # noqa: E402
from pan_mat_vfx import _keyframe_val, _map_range, _math, _mix, _new_mat, _noise, _obj_vec  # noqa: E402


def _add_bump(nt: Any, h: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, dist
    nt.links.new(h, bp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _add_pointiness_wear(nt: Any, bsdf: Any, root: Any, edge_rgba: tuple[float, float, float, float], strength: float = 0.28) -> None:
    """Noise-masked Pointiness edge highlight (prevents uniform pale-white rim bands)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brk = _map_range(nt, _noise(nt, _obj_vec(nt, root), 52.0, detail=5.0, rough=0.68), 0.30, 0.74, 0.12, 1.0)
    edge = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.518, 0.580, 0.0, 1.0), brk, True), strength, True)
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        out_c = _mix(nt, "RGBA", edge, src, edge_rgba)
    else:
        out_c = _mix(nt, "RGBA", edge, tuple(bc.default_value), edge_rgba)
    nt.links.new(out_c, bc)


def _fetch_pbr(sources: tuple[tuple[str, str, str], ...]) -> dict[str, Path] | None:
    for kind, asset_id, res in sources:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if kind == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
            if maps:
                return maps
        except Exception:  # noqa: BLE001
            continue
    return None


def _build_cast_iron(pan_root: Any) -> Any:
    """Heavy seasoned black pebbled sand-cast iron (2K Metal046B PBR + local Voronoi sand-pebble bump)."""
    maps = _fetch_pbr((("acg", "Metal046B", "2K-JPG"), ("acg", "Metal009", "2K-JPG")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_CastIron_Seasoned", maps, scale=6.5, box_projection=True, box_blend=0.25,
            normal_strength=0.75, roughness_mult=1.18, tint_rgba=(0.085, 0.090, 0.098, 1.0), coord_object=pan_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_CastIron_Seasoned")
    vec = _obj_vec(nt, pan_root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 420.0
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = 0.25
    nt.links.new(vec, vor.inputs["Vector"])
    peb_n = _noise(nt, vec, 260.0, detail=8.0, rough=0.72)
    patina = _noise(nt, vec, 18.0, detail=5.0, rough=0.58)
    peb = _math(nt, "ADD", _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.55), _math(nt, "MULTIPLY", peb_n, 0.45), True)
    if not maps:
        nt.links.new(_mix(nt, "RGBA", patina, (0.020, 0.022, 0.026, 1.0), (0.040, 0.044, 0.050, 1.0)), bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        src_r = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(_map_range(nt, src_r, 0.0, 1.0, 0.34, 0.52), bsdf.inputs["Roughness"])
    else:
        nt.links.new(_map_range(nt, patina, 0.2, 0.8, 0.34, 0.52), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.84
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.16
        bsdf.inputs["Coat Roughness"].default_value = 0.36
    _add_pointiness_wear(nt, bsdf, pan_root, (0.14, 0.15, 0.17, 1.0), strength=0.30)
    _add_bump(nt, peb, bsdf, 0.52, 0.00075)
    return mat


def _build_cast_iron_cut(pan_root: Any) -> Any:
    """Dark fractured metallic graphite-iron (`0.032..0.072`, fine crystalline Voronoi F1 + AO, Metallic 0.91, Rough 0.27..0.40)."""
    mat, nt, bsdf, _ = _new_mat("Mat_CastIron_CutFace")
    vec = _obj_vec(nt, pan_root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 1280.0
    nt.links.new(vec, vor.inputs["Vector"])
    grain = _noise(nt, vec, 640.0, detail=10.0, rough=0.80)
    flake = _noise(nt, vec, 165.0, detail=6.0, rough=0.70, dist=0.30)
    mix_g = _math(nt, "ADD", _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.48), _math(nt, "MULTIPLY", grain, 0.52), True)
    shade = _math(nt, "MULTIPLY", mix_g, _map_range(nt, flake, 0.18, 0.82, 0.55, 1.0), True)
    raw_c = _mix(nt, "RGBA", shade, (0.032, 0.035, 0.040, 1.0), (0.072, 0.076, 0.084, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.008
    ao_fac = _map_range(nt, ao.outputs["AO"], 0.0, 1.0, 0.55, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", ao_fac, (0.016, 0.018, 0.022, 1.0), raw_c), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, mix_g, 0.15, 0.85, 0.27, 0.40), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.91
    _add_bump(nt, mix_g, bsdf, 0.66, 0.00032)
    return mat


def _build_rear_cast_brand(pan_root: Any) -> Any:
    """Authentic cast-in iron relief lettering: weathered dark cast iron w/ subtle lighter brushed top bevels."""
    mat, nt, bsdf, _ = _new_mat("Mat_Brand_RearCastIron")
    vec = _obj_vec(nt, pan_root)
    peb = _noise(nt, vec, 320.0, detail=7.0, rough=0.72)
    patina = _noise(nt, vec, 36.0, detail=5.0, rough=0.60)
    nt.links.new(_mix(nt, "RGBA", patina, (0.042, 0.046, 0.052, 1.0), (0.082, 0.088, 0.096, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, peb, 0.2, 0.8, 0.32, 0.48), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.86
    # Subtle lighter brushed specular sheen on raised letter edges so GOYAL S MO reads crisply as cast-in iron
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brk = _map_range(nt, _noise(nt, vec, 68.0, detail=4.0), 0.25, 0.78, 0.45, 1.0)
    bev_w = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.506, 0.545, 0.0, 1.0, "SMOOTHSTEP"), brk, True)
    src_c = bsdf.inputs["Base Color"].links[0].from_socket
    nt.links.remove(bsdf.inputs["Base Color"].links[0])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "MULTIPLY", bev_w, 0.82, True), src_c, (0.28, 0.30, 0.33, 1.0)), bsdf.inputs["Base Color"])
    _add_bump(nt, peb, bsdf, 0.38, 0.00045)
    return mat


def _build_butcher_block(bench_root: Any) -> Any:
    """Warm oiled maple/oak butcher-block ballistic test bench (`Wood051` 2K PBR)."""
    maps = _fetch_pbr((("acg", "Wood051", "2K-JPG"), ("ph", "wood_table_001", "2k")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_ButcherBlock_Bench", maps, scale=1.8, box_projection=True, box_blend=0.20,
            normal_strength=0.42, roughness_mult=1.05, tint_rgba=(0.68, 0.46, 0.26, 1.0), coord_object=bench_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        if bsdf.inputs["Roughness"].is_linked:
            src_r = bsdf.inputs["Roughness"].links[0].from_socket
            nt.links.remove(bsdf.inputs["Roughness"].links[0])
            nt.links.new(_map_range(nt, src_r, 0.0, 1.0, 0.38, 0.56), bsdf.inputs["Roughness"])
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_ButcherBlock_Bench")
        g = _noise(nt, _obj_vec(nt, bench_root, (12.0, 2.5, 2.5)), 4.5, detail=7.0, rough=0.62)
        nt.links.new(_mix(nt, "RGBA", g, (0.28, 0.15, 0.065, 1.0), (0.48, 0.28, 0.13, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, g, 0.2, 0.8, 0.38, 0.54), bsdf.inputs["Roughness"])
        _add_bump(nt, g, bsdf, 0.16, 0.0008)
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.14, 0.34
    return mat


def _build_metals(roots: dict[str, Any]) -> dict[str, Any]:
    """Build machined vise steel, sleek axially-rifled 9mm copper FMJ (w/ impact nose scuff), lead, brass & pistol."""
    out: dict[str, Any] = {}
    maps = _fetch_pbr((("acg", "Metal009", "2K-JPG"), ("acg", "Metal048B", "2K-JPG")))
    if maps:
        m_v = cc0_assets.build_pbr_material(
            "Mat_Vise_Steel", maps, scale=3.2, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=1.10, tint_rgba=(0.14, 0.17, 0.21, 1.0), coord_object=roots["vise"],
        )
        nt, bsdf = m_v.node_tree, next(n for n in m_v.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value = 0.88
    else:
        m_v, nt, bsdf, _ = _new_mat("Mat_Vise_Steel")
        n = _noise(nt, _obj_vec(nt, roots["vise"]), 24.0)
        nt.links.new(_mix(nt, "RGBA", n, (0.06, 0.08, 0.10, 1.0), (0.12, 0.15, 0.19, 1.0)), bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.88, 0.34
    _add_pointiness_wear(nt, bsdf, roots["vise"], (0.34, 0.38, 0.44, 1.0), strength=0.30)
    out["vise_steel"] = m_v

    # Sleek rifled Copper 9mm FMJ Jacket (stretched axially along X — ZERO vertical stripes!) + post-impact nose scuff
    m_cu, nt, bsdf, _ = _new_mat("Mat_Copper_9mm")
    vec_b = _obj_vec(nt, roots["bullet"])
    gn = _noise(nt, _obj_vec(nt, roots["bullet"], (4.5, 42.0, 42.0)), 2.8, detail=5.0, rough=0.52)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_b, sep.inputs["Vector"])
    nose_z = _map_range(nt, sep.outputs["X"], -0.017, -0.002, 0.0, 1.0, "SMOOTHSTEP")
    scuff_n = _map_range(nt, _noise(nt, vec_b, 160.0, detail=7.0, rough=0.72), 0.28, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    v_sc = nt.nodes.new("ShaderNodeValue")
    v_sc.name = v_sc.label = "BulletScuff"
    v_sc.outputs[0].default_value = 0.0
    scuff_m = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", nose_z, scuff_n, True), v_sc.outputs[0], True)

    base_cu = _mix(nt, "RGBA", gn, (0.62, 0.29, 0.12, 1.0), (0.78, 0.40, 0.18, 1.0))
    nt.links.new(_mix(nt, "RGBA", scuff_m, base_cu, (0.20, 0.14, 0.10, 1.0)), bsdf.inputs["Base Color"])
    base_r = _map_range(nt, gn, 0.2, 0.8, 0.16, 0.25)
    nt.links.new(_mix(nt, "FLOAT", scuff_m, base_r, 0.46), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.96
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.35
    _add_bump(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", gn, 0.35), _math(nt, "MULTIPLY", scuff_m, 0.65), True), bsdf, 0.08, 0.00009)
    _keyframe_val(m_cu, "BulletScuff", ((1, 0.0), (350, 0.0), (465, 0.35), (565, 0.72), (626, 0.92), (984, 0.92)))
    out["copper_jacket"] = m_cu

    for key, nm, col, met, rgh in (
        ("brass_casing", "Mat_Brass_Casing", (0.72, 0.54, 0.18, 1.0), 0.96, 0.22),
        ("lead_core", "Mat_Lead_Core", (0.10, 0.11, 0.13, 1.0), 0.94, 0.36),
        ("brand_lettering", "Mat_Brand_GoyalSMo", (0.64, 0.67, 0.70, 1.0), 0.86, 0.28),
        ("pistol_dark", "Mat_Pistol_Nitrided", (0.032, 0.036, 0.042, 1.0), 0.86, 0.34),
    ):
        m, _, b, _ = _new_mat(nm)
        b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = col, met, rgh
        out[key] = m
    return out


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all S3-07 V4 cast-iron studio PBR & local-space VFX shaders."""
    mats: dict[str, Any] = {
        "cast_iron": _build_cast_iron(local_roots["pan"]),
        "cast_iron_cut": _build_cast_iron_cut(local_roots["pan"]),
        "cast_brand_rear": _build_rear_cast_brand(local_roots["pan"]),
        "butcher_block": _build_butcher_block(local_roots["bench"]),
    }
    mats.update(_build_metals(local_roots))
    mats.update(pan_mat_vfx.build_vfx_materials(local_roots))
    return mats
