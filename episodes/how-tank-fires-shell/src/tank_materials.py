"""tank_materials.py — Episode #05 Parkerized Gunmetal, CARC Desert Steel, Scorched Brass, Hydraulic Oil & Seamless Sand (<= 280 lines)."""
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
import tank_mat_surfaces as TMS  # noqa: E402
import tank_mat_vfx as TMV  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]
_PBR_CACHE: dict[tuple[str, str], dict[str, Path]] = {}


def _pick_root(local_roots: dict[str, Any] | None, preferred: str = "hero") -> Any:
    if not local_roots:
        return None
    return local_roots.get(preferred) or local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def _fetch_pbr(source: str, asset_id: str) -> dict[str, Path]:
    key = (source, asset_id)
    if key not in _PBR_CACHE:
        try:
            _PBR_CACHE[key] = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG") if source == "ambientcg" else cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        except Exception:  # noqa: BLE001
            _PBR_CACHE[key] = {}
    return _PBR_CACHE[key]


def _add_milling_streaks(nt: Any, bsdf: Any, root: Any, strength: float = 0.12) -> None:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 46.0, 7.0, 0.62
    nt.links.new(TMS._obj_vec(nt, root, (1.2, 26.0, 26.0)), ns.inputs["Vector"])
    TMS._add_bump(nt, ns.outputs["Fac"], bsdf, strength, 0.00024)


def _pbr_surface(
    name: str, source: str, asset_id: str, root: Any, *, scale: float, tint: RGBA,
    rough_mult: float = 1.0, rough_range: tuple[float, float] | None = None, norm_str: float = 0.68,
    metallic: float | None = None, aniso: float = 0.0, spec_ior: float = 0.46, coat: float = 0.0, coat_r: float = 0.18,
    spec_tint: RGBA = (0.16, 0.18, 0.20, 1.0), sheen_tint: RGBA = (0.02, 0.02, 0.02, 1.0),
    ao_dark: RGBA | None = None, ao_dist: float = 0.04, edge_col: RGBA | None = None, edge_rough: float = 0.22,
    fallback_col: RGBA = (0.05, 0.055, 0.065, 1.0), fallback_rough: float = 0.34, mill_str: float = 0.0,
) -> bpy.types.Material:
    maps = _fetch_pbr(source, asset_id)
    keep = {k: maps[k] for k in ("albedo", "normal", "roughness", "metallic", "ao") if k in maps}
    if keep:
        mat = cc0.build_pbr_material(
            name, keep, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=root,
        )
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if not keep:
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = fallback_col, fallback_rough
    if rough_range is not None and bsdf.inputs["Roughness"].is_linked:
        r_src = TMS._unlink(nt, bsdf.inputs["Roughness"])
        nt.links.new(TMS._map_range(nt, r_src, 0.0, 1.0, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    if metallic is not None:
        TMS._unlink(nt, bsdf.inputs["Metallic"])
        bsdf.inputs["Metallic"].default_value = float(metallic)
    for names, val in (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_ior),
        (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r),
        (("Specular Tint",), spec_tint), (("Sheen Tint",), sheen_tint), (("Sheen Weight", "Sheen"), 0.0),
    ):
        TMS._set_in(bsdf, names, val)
    if mill_str > 0.0:
        _add_milling_streaks(nt, bsdf, root, mill_str)
    if ao_dark is not None:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(ao_dist)
        src, bv = TMS._unlink(nt, bsdf.inputs["Base Color"]), tuple(bsdf.inputs["Base Color"].default_value)
        nt.links.new(TMS._mix(nt, "RGBA", TMS._map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), ao_dark, bv, b_sock=src), bsdf.inputs["Base Color"])
    if edge_col is not None:
        geom, ns, mul = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMath")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 6.0
        nt.links.new(TMS._obj_vec(nt, root), ns.inputs["Vector"])
        mul.operation, mul.use_clamp = "MULTIPLY", True
        nt.links.new(TMS._map_range(nt, geom.outputs["Pointiness"], 0.518, 0.585, 0.0, 1.0, "SMOOTHSTEP"), mul.inputs[0])
        nt.links.new(TMS._map_range(nt, ns.outputs["Fac"], 0.25, 0.80, 0.16, 0.44), mul.inputs[1])
        for sock, dtype, tgt in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_rough)):
            s0 = TMS._unlink(nt, sock)
            bv = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
            nt.links.new(TMS._mix(nt, dtype, mul.outputs["Value"], bv, tgt, a_sock=s0), sock)
    return mat


def _build_combustible_case(hero: Any) -> bpy.types.Material:
    mat = _pbr_surface(
        "Mat_Tank_CombustibleCase", "polyhaven", "dry_ground_01", hero,
        scale=5.2, tint=(0.078, 0.108, 0.046, 1.0), rough_mult=1.08, rough_range=(0.68, 0.86), norm_str=0.28,
        metallic=0.02, spec_ior=0.24, spec_tint=(0.08, 0.10, 0.05, 1.0), sheen_tint=(0.03, 0.04, 0.02, 1.0),
        ao_dark=(0.014, 0.020, 0.008, 1.0), ao_dist=0.025, fallback_col=(0.062, 0.088, 0.036, 1.0), fallback_rough=0.78,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bp, ns, sep = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
    bp.name, bp.label, bp.outputs[0].default_value = "BurnProgress", "BurnProgress", 0.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 26.0, 6.0, 0.65
    nt.links.new(TMS._obj_vec(nt, hero, (2.2, 4.4, 4.4)), ns.inputs["Vector"])
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    bp_gate = TMS._map_range(nt, bp.outputs[0], 0.0, 0.02, 0.0, 1.0, "SMOOTHSTEP")
    m_sc, m_sub, ember, m_ch, m_em, m_eg = (nt.nodes.new("ShaderNodeMath") for _ in range(6))
    m_sc.operation, m_sub.operation, m_em.operation = "MULTIPLY", "SUBTRACT", "MULTIPLY"
    for n in (ember, m_ch, m_eg):
        n.operation, n.use_clamp = "MULTIPLY", True
    nt.links.new(bp.outputs[0], m_sc.inputs[0])
    m_sc.inputs[1].default_value = 1.25
    nt.links.new(m_sc.outputs["Value"], m_sub.inputs[0])
    nt.links.new(TMS._mix(nt, "FLOAT", 0.24, 0.0, 1.0, a_sock=sep.outputs["X"], b_sock=ns.outputs["Fac"]), m_sub.inputs[1])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], -0.06, 0.12, 0.0, 1.0, "SMOOTHSTEP"), m_ch.inputs[0])
    nt.links.new(bp_gate, m_ch.inputs[1])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], -0.05, 0.04, 0.0, 1.0, "SMOOTHSTEP"), ember.inputs[0])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], 0.04, 0.22, 1.0, 0.0, "SMOOTHSTEP"), ember.inputs[1])
    src_col = TMS._unlink(nt, bsdf.inputs["Base Color"])
    nt.links.new(TMS._mix(nt, "RGBA", m_ch.outputs["Value"], (0.06, 0.085, 0.035, 1.0), (0.010, 0.008, 0.007, 1.0), a_sock=src_col), bsdf.inputs["Base Color"])
    TMS._set_in(bsdf, ("Emission Color", "Emission"), (1.0, 0.42, 0.012, 1.0))
    nt.links.new(ember.outputs["Value"], m_eg.inputs[0])
    nt.links.new(bp_gate, m_eg.inputs[1])
    nt.links.new(m_eg.outputs["Value"], m_em.inputs[0])
    m_em.inputs[1].default_value = 12.0
    nt.links.new(m_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def _build_stencil_mat(name: str, col_a: RGBA, col_b: RGBA, hero: Any) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, ns = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 5.0
    nt.links.new(TMS._obj_vec(nt, hero), ns.inputs["Vector"])
    nt.links.new(TMS._mix(nt, "RGBA", ns.outputs["Fac"], col_a, col_b), bsdf.inputs["Base Color"])
    nt.links.new(TMS._map_range(nt, ns.outputs["Fac"], 0.20, 0.80, 0.48, 0.64), bsdf.inputs["Roughness"])
    TMS._set_in(bsdf, ("Metallic",), 0.05)
    TMS._set_in(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    TMS._set_in(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    TMS._add_bump(nt, ns.outputs["Fac"], bsdf, 0.05, 0.00015)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    hero, env_root = None, _pick_root(local_roots, "env")
    hyd_blue = TMS.build_hydraulic_blue(hero)
    stub_brass = TMS.add_scorch_gradient(_pbr_surface(
        "Mat_Tank_StubBrass", "ambientcg", "Metal009", hero, scale=3.60, tint=(0.82, 0.54, 0.14, 1.0),
        rough_mult=0.44, rough_range=(0.16, 0.34), norm_str=0.26, metallic=0.96, aniso=0.50, spec_ior=0.58,
        coat=0.10, coat_r=0.14, spec_tint=(0.76, 0.54, 0.18, 1.0), ao_dark=(0.06, 0.04, 0.012, 1.0),
        ao_dist=0.024, edge_col=(0.96, 0.78, 0.34, 1.0), edge_rough=0.14, fallback_col=(0.80, 0.54, 0.14, 1.0), fallback_rough=0.22, mill_str=0.08,
    ), hero)
    mats: dict[str, Any] = {
        "armor_tan": TMS.build_seamless_metal("Mat_Tank_ArmorTan_CARC", (0.20, 0.16, 0.10, 1.0), (0.28, 0.22, 0.14, 1.0), 0.72, 0.84, 0.06, hero, (0.9, 1.4, 1.4), 0.16, (0.18, 0.15, 0.11, 1.0)),
        "barrel_clamp_matte": TMS.build_seamless_metal("Mat_Tank_BarrelClampMatte", (0.028, 0.032, 0.038, 1.0), (0.052, 0.056, 0.064, 1.0), 0.52, 0.64, 0.62, hero, (2.4, 4.0, 4.0), 0.12),
        "recoil_jacket": TMS.build_seamless_metal("Mat_Tank_RecoilJacket", (0.022, 0.025, 0.030, 1.0), (0.044, 0.048, 0.056, 1.0), 0.38, 0.52, 0.78, hero, (0.8, 12.0, 12.0), 0.16, (0.14, 0.16, 0.20, 1.0)),
        "propellant_stick": TMS.build_seamless_metal("Mat_Tank_PropellantStick", (0.075, 0.060, 0.042, 1.0), (0.135, 0.110, 0.072, 1.0), 0.48, 0.64, 0.04, hero, (4.0, 10.0, 10.0), 0.18),
        "turret_interior": _pbr_surface(
            "Mat_Tank_TurretInterior", "ambientcg", "PaintedMetal006", env_root, scale=1.25, tint=(0.052, 0.060, 0.050, 1.0),
            rough_mult=1.12, rough_range=(0.52, 0.72), norm_str=0.62, metallic=0.32, spec_ior=0.30,
            ao_dark=(0.006, 0.008, 0.006, 1.0), ao_dist=0.14, edge_col=(0.16, 0.18, 0.18, 1.0), edge_rough=0.36, fallback_col=(0.045, 0.052, 0.044, 1.0), fallback_rough=0.60,
        ),
        "breech_steel": _pbr_surface(
            "Mat_Tank_BreechSteel", "ambientcg", "Metal046B", hero, scale=2.40, tint=(0.048, 0.052, 0.060, 1.0),
            rough_mult=0.78, rough_range=(0.26, 0.38), norm_str=0.42, metallic=0.88, aniso=0.48, spec_ior=0.44,
            coat=0.06, coat_r=0.22, ao_dark=(0.007, 0.008, 0.010, 1.0), ao_dist=0.055,
            edge_col=(0.22, 0.25, 0.30, 1.0), edge_rough=0.20, fallback_col=(0.048, 0.052, 0.060, 1.0), fallback_rough=0.32, mill_str=0.12,
        ),
        "breech_wedge": TMS.build_breech_wedge_mat(hero),
        "bore_steel": _pbr_surface(
            "Mat_Tank_BoreSteel", "ambientcg", "Metal038", hero, scale=3.00, tint=(0.075, 0.080, 0.092, 1.0),
            rough_mult=0.72, rough_range=(0.22, 0.34), norm_str=0.32, metallic=0.92, aniso=0.60, spec_ior=0.44,
            ao_dark=(0.008, 0.009, 0.010, 1.0), ao_dist=0.04, fallback_col=(0.055, 0.060, 0.070, 1.0), fallback_rough=0.28, mill_str=0.10,
        ),
        "chrome_piston": _pbr_surface(
            "Mat_Tank_ChromePiston", "ambientcg", "Metal009", hero, scale=3.20, tint=(0.74, 0.77, 0.82, 1.0),
            rough_mult=0.26, rough_range=(0.08, 0.16), norm_str=0.18, metallic=0.99, aniso=0.62, spec_ior=0.68,
            coat=0.20, coat_r=0.06, spec_tint=(0.68, 0.72, 0.78, 1.0), fallback_col=(0.72, 0.75, 0.80, 1.0), fallback_rough=0.11,
        ),
        "gunmetal_dark": _pbr_surface(
            "Mat_Tank_GunmetalDark", "ambientcg", "Metal038", hero, scale=2.60, tint=(0.032, 0.036, 0.044, 1.0),
            rough_mult=0.82, rough_range=(0.28, 0.42), norm_str=0.48, metallic=0.88, aniso=0.46, spec_ior=0.40,
            ao_dark=(0.005, 0.006, 0.007, 1.0), ao_dist=0.045, edge_col=(0.18, 0.20, 0.24, 1.0), edge_rough=0.22, fallback_col=(0.030, 0.034, 0.042, 1.0), fallback_rough=0.36, mill_str=0.10,
        ),
        "combustible_case": _build_combustible_case(hero),
        "stub_brass": stub_brass,
        "tungsten_dart": _pbr_surface(
            "Mat_Tank_TungstenDart", "ambientcg", "Metal038", hero, scale=4.50, tint=(0.18, 0.20, 0.24, 1.0),
            rough_mult=0.44, rough_range=(0.14, 0.26), norm_str=0.30, metallic=0.97, aniso=0.60, spec_ior=0.62,
            ao_dark=(0.014, 0.016, 0.020, 1.0), ao_dist=0.016, edge_col=(0.62, 0.66, 0.74, 1.0), edge_rough=0.12, fallback_col=(0.18, 0.20, 0.24, 1.0), fallback_rough=0.20, mill_str=0.08,
        ),
        "sabot_alu": _pbr_surface(
            "Mat_Tank_SabotAlu", "ambientcg", "Metal009", hero, scale=3.80, tint=(0.68, 0.72, 0.78, 1.0),
            rough_mult=0.40, rough_range=(0.14, 0.26), norm_str=0.26, metallic=0.98, aniso=0.64, spec_ior=0.62,
            ao_dark=(0.07, 0.08, 0.09, 1.0), ao_dist=0.020, edge_col=(0.90, 0.94, 0.98, 1.0), edge_rough=0.12, fallback_col=(0.64, 0.68, 0.74, 1.0), fallback_rough=0.20, mill_str=0.10,
        ),
        "gold_highlight": _pbr_surface(
            "Mat_Tank_GoldHighlight", "ambientcg", "Metal009", hero, scale=3.40, tint=(0.92, 0.64, 0.14, 1.0),
            rough_mult=0.34, norm_str=0.24, metallic=0.98, aniso=0.52, spec_ior=0.62, coat=0.16, coat_r=0.08,
            spec_tint=(0.88, 0.68, 0.24, 1.0), fallback_col=(0.88, 0.62, 0.14, 1.0), fallback_rough=0.18,
        ),
        "stencil_brand": _build_stencil_mat("Mat_Tank_StencilBrand", (0.76, 0.68, 0.44, 1.0), (0.92, 0.85, 0.60, 1.0), hero),
        "stencil_black": _build_stencil_mat("Mat_Tank_StencilBlack", (0.010, 0.010, 0.010, 1.0), (0.024, 0.024, 0.022, 1.0), hero),
        "hydraulic_blue": hyd_blue,
        "hydraulic_amber": hyd_blue,
        "desert_sand": TMS.build_desert_sand(env_root),
        "desert_rock": _pbr_surface(
            "Mat_Tank_DesertRock", "polyhaven", "aerial_rocks_04", env_root, scale=0.45, tint=(0.38, 0.28, 0.18, 1.0),
            rough_mult=1.08, rough_range=(0.84, 0.96), norm_str=0.90, metallic=0.0, spec_ior=0.20,
            ao_dark=(0.08, 0.05, 0.03, 1.0), ao_dist=0.35, fallback_col=(0.30, 0.22, 0.14, 1.0), fallback_rough=0.92,
        ),
    }
    mats.update(TMV.build_vfx_materials(local_roots))
    return mats
