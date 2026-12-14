"""tank_materials.py — Cinema V2 2K Weathered PBR Gun Steel, CARC Armor, Chrome Rods, Tungsten Dart & Sabot (<= 270 lines)."""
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


def _add_milling_streaks(nt: Any, bsdf: Any, root: Any, strength: float = 0.12, scale_vec: VEC3 = (1.2, 28.0, 28.0)) -> None:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 52.0, 7.0, 0.62
    nt.links.new(TMS._obj_vec(nt, root, scale_vec), ns.inputs["Vector"])
    TMS._add_bump(nt, ns.outputs["Fac"], bsdf, strength, 0.00024)


def _pbr_surface(
    name: str, source: str, asset_id: str, root: Any, *, scale: float, tint: RGBA,
    rough_mult: float = 1.0, rough_range: tuple[float, float] | None = None, norm_str: float = 0.68,
    metallic: float | None = None, aniso: float = 0.0, spec_ior: float = 0.48, coat: float = 0.0, coat_r: float = 0.16,
    spec_tint: RGBA = (0.18, 0.20, 0.24, 1.0), sheen_tint: RGBA = (0.02, 0.02, 0.02, 1.0),
    ao_dark: RGBA | None = None, ao_dist: float = 0.05, edge_col: RGBA | None = None, edge_rough: float = 0.18,
    fallback_col: RGBA = (0.05, 0.055, 0.065, 1.0), fallback_rough: float = 0.32, mill_str: float = 0.0,
    desat: float | None = None,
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
    if keep and desat is not None:
        for nd in list(nt.nodes):
            if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB":
                dsts = [lk.to_socket for lk in list(nd.outputs["Color"].links)]
                for lk in list(nd.outputs["Color"].links):
                    nt.links.remove(lk)
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Saturation"].default_value = float(desat)
                nt.links.new(nd.outputs["Color"], hsv.inputs["Color"])
                for dst in dsts:
                    nt.links.new(hsv.outputs["Color"], dst)
                break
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
        TMS._apply_ao_and_edge(nt, bsdf, root, ao_dark, edge_col, edge_rough, ao_dist=ao_dist)
    return mat


def _build_combustible_case(hero: Any) -> bpy.types.Material:
    """Smooth matte resin-impregnated cellulose-nitrocellulose casing (true olive-tan, ZERO glossy blowout)."""
    mat = _pbr_surface(
        "Mat_Tank_CombustibleCase", "polyhaven", "rough_linen", hero,
        scale=9.5, tint=(0.085, 0.105, 0.052, 1.0), rough_mult=1.0, rough_range=(0.70, 0.84), norm_str=0.12,
        metallic=0.02, spec_ior=0.16, coat=0.0, coat_r=0.42, spec_tint=(0.06, 0.08, 0.04, 1.0),
        ao_dark=(0.012, 0.016, 0.008, 1.0), ao_dist=0.026, fallback_col=(0.055, 0.068, 0.034, 1.0), fallback_rough=0.78, desat=0.0,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    # Subtle axial pressed-cellulose fiber micro-grain
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 42.0, 1.6, 3.0
    nt.links.new(TMS._obj_vec(nt, hero, (1.4, 3.8, 3.8)), wv.inputs["Vector"])
    TMS._add_bump(nt, wv.outputs["Fac"], bsdf, 0.04, 0.00016)

    bp, ns, sep = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
    bp.name, bp.label, bp.outputs[0].default_value = "BurnProgress", "BurnProgress", 0.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 28.0, 7.0, 0.68
    nt.links.new(TMS._obj_vec(nt, hero, (2.2, 4.6, 4.6)), ns.inputs["Vector"])
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    bp_gate = TMS._map_range(nt, bp.outputs[0], 0.0, 0.02, 0.0, 1.0, "SMOOTHSTEP")
    m_sc, m_sub, ember, m_ch, m_em, m_eg = (nt.nodes.new("ShaderNodeMath") for _ in range(6))
    m_sc.operation, m_sub.operation, m_em.operation = "MULTIPLY", "SUBTRACT", "MULTIPLY"
    for n in (ember, m_ch, m_eg):
        n.operation, n.use_clamp = "MULTIPLY", True
    nt.links.new(bp.outputs[0], m_sc.inputs[0]); m_sc.inputs[1].default_value = 1.25
    nt.links.new(m_sc.outputs["Value"], m_sub.inputs[0])
    nt.links.new(TMS._mix(nt, "FLOAT", 0.26, 0.0, 1.0, a_sock=sep.outputs["X"], b_sock=ns.outputs["Fac"]), m_sub.inputs[1])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], -0.06, 0.12, 0.0, 1.0, "SMOOTHSTEP"), m_ch.inputs[0])
    nt.links.new(bp_gate, m_ch.inputs[1])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], -0.05, 0.04, 0.0, 1.0, "SMOOTHSTEP"), ember.inputs[0])
    nt.links.new(TMS._map_range(nt, m_sub.outputs["Value"], 0.04, 0.22, 1.0, 0.0, "SMOOTHSTEP"), ember.inputs[1])
    src_col = TMS._unlink(nt, bsdf.inputs["Base Color"])
    nt.links.new(TMS._mix(nt, "RGBA", m_ch.outputs["Value"], (0.06, 0.085, 0.035, 1.0), (0.008, 0.007, 0.006, 1.0), a_sock=src_col), bsdf.inputs["Base Color"])
    em_col = TMS._mix(nt, "RGBA", ember.outputs["Value"], (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(ember.outputs["Value"], m_eg.inputs[0]); nt.links.new(bp_gate, m_eg.inputs[1])
    nt.links.new(m_eg.outputs["Value"], m_em.inputs[0]); m_em.inputs[1].default_value = 13.5
    nt.links.new(m_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def _build_stencil_mat(
    name: str, col_a: RGBA, col_b: RGBA, hero: Any, rough_range: tuple[float, float] = (0.54, 0.72), spec: float = 0.18,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, ns = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 5.0
    nt.links.new(TMS._obj_vec(nt, hero), ns.inputs["Vector"])
    nt.links.new(TMS._mix(nt, "RGBA", ns.outputs["Fac"], col_a, col_b), bsdf.inputs["Base Color"])
    nt.links.new(TMS._map_range(nt, ns.outputs["Fac"], 0.20, 0.80, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    TMS._set_in(bsdf, ("Metallic",), 0.02)
    TMS._set_in(bsdf, ("Specular IOR Level", "Specular"), spec)
    TMS._set_in(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    TMS._add_bump(nt, ns.outputs["Fac"], bsdf, 0.05, 0.00014)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Cinema V2 weathered 2K PBR surfaces + AgX-calibrated VFX materials."""
    hero, env_root = None, _pick_root(local_roots, "env")
    hyd_blue = TMS.build_hydraulic_blue(hero)
    stub_brass = TMS.add_scorch_gradient(_pbr_surface(
        "Mat_Tank_StubBrass", "ambientcg", "Metal009", hero, scale=3.80, tint=(0.86, 0.58, 0.16, 1.0),
        rough_mult=0.40, rough_range=(0.12, 0.22), norm_str=0.26, metallic=0.98, aniso=0.54, spec_ior=0.62,
        coat=0.14, coat_r=0.10, spec_tint=(0.86, 0.62, 0.22, 1.0), ao_dark=(0.045, 0.030, 0.009, 1.0),
        ao_dist=0.028, edge_col=(0.98, 0.82, 0.38, 1.0), edge_rough=0.10, fallback_col=(0.84, 0.58, 0.16, 1.0), fallback_rough=0.17, mill_str=0.08,
    ), hero)
    breech_wedge = TMS.attach_wedge_lock_pulse(_pbr_surface(
        "Mat_Tank_BreechWedge", "ambientcg", "Metal009", hero, scale=4.00, tint=(0.066, 0.078, 0.098, 1.0),
        rough_mult=0.68, rough_range=(0.24, 0.34), norm_str=0.26, metallic=0.93, aniso=0.55, spec_ior=0.50,
        coat=0.10, coat_r=0.16, ao_dark=(0.005, 0.006, 0.008, 1.0), ao_dist=0.055,
        edge_col=(0.095, 0.105, 0.135, 1.0), edge_rough=0.18, fallback_col=(0.020, 0.024, 0.030, 1.0), fallback_rough=0.28, mill_str=0.10, desat=0.0,
    ), hero)
    tungsten_dart = TMS.attach_dart_tip_heating(_pbr_surface(
        "Mat_Tank_TungstenDart", "ambientcg", "Metal038", hero, scale=5.00, tint=(0.20, 0.22, 0.27, 1.0),
        rough_mult=0.38, rough_range=(0.11, 0.23), norm_str=0.32, metallic=0.98, aniso=0.66, spec_ior=0.66,
        coat=0.10, coat_r=0.14, ao_dark=(0.012, 0.014, 0.018, 1.0), ao_dist=0.018,
        edge_col=(0.72, 0.76, 0.84, 1.0), edge_rough=0.10, fallback_col=(0.20, 0.22, 0.26, 1.0), fallback_rough=0.18, mill_str=0.10,
    ), hero)
    mats: dict[str, Any] = {
        "armor_tan": _pbr_surface(
            "Mat_Tank_ArmorTan_CARC", "ambientcg", "Metal038", hero, scale=1.45, tint=(0.44, 0.35, 0.22, 1.0),
            rough_mult=1.10, rough_range=(0.68, 0.84), norm_str=0.42, metallic=0.06, spec_ior=0.24,
            ao_dark=(0.055, 0.044, 0.028, 1.0), ao_dist=0.08, edge_col=(0.54, 0.44, 0.30, 1.0), edge_rough=0.52,
            fallback_col=(0.42, 0.33, 0.21, 1.0), fallback_rough=0.78, desat=0.10,
        ),
        "barrel_clamp_matte": _pbr_surface(
            "Mat_Tank_BarrelClampMatte", "ambientcg", "Metal038", hero, scale=3.20, tint=(0.040, 0.042, 0.045, 1.0),
            rough_mult=0.92, rough_range=(0.50, 0.66), norm_str=0.40, metallic=0.64, aniso=0.35, spec_ior=0.32,
            ao_dark=(0.005, 0.006, 0.007, 1.0), ao_dist=0.035, edge_col=(0.14, 0.16, 0.18, 1.0), edge_rough=0.36,
            fallback_col=(0.040, 0.042, 0.045, 1.0), fallback_rough=0.58, mill_str=0.08, desat=0.10,
        ),
        "recoil_jacket": _pbr_surface(
            "Mat_Tank_RecoilJacket", "ambientcg", "Metal009", hero, scale=3.60, tint=(0.058, 0.070, 0.090, 1.0),
            rough_mult=0.72, rough_range=(0.25, 0.36), norm_str=0.26, metallic=0.91, aniso=0.55, spec_ior=0.48,
            coat=0.08, coat_r=0.18, ao_dark=(0.005, 0.006, 0.007, 1.0), ao_dist=0.045,
            edge_col=(0.09, 0.10, 0.13, 1.0), edge_rough=0.20, fallback_col=(0.018, 0.022, 0.028, 1.0), fallback_rough=0.30, mill_str=0.10, desat=0.0,
        ),
        "propellant_stick": TMS.build_seamless_metal(
            "Mat_Tank_PropellantStick", (0.014, 0.015, 0.018, 1.0), (0.024, 0.026, 0.030, 1.0),
            0.38, 0.52, 0.22, hero, (1.4, 24.0, 24.0), bump_str=0.08, edge_col=(0.036, 0.038, 0.044, 1.0),
        ),
        "turret_interior": _pbr_surface(
            "Mat_Tank_TurretInterior", "ambientcg", "Metal032", env_root, scale=2.20, tint=(0.042, 0.052, 0.045, 1.0),
            rough_mult=1.12, rough_range=(0.76, 0.88), norm_str=0.20, metallic=0.14, spec_ior=0.20,
            ao_dark=(0.004, 0.005, 0.004, 1.0), ao_dist=0.16, edge_col=(0.055, 0.065, 0.058, 1.0), edge_rough=0.58,
            fallback_col=(0.020, 0.024, 0.021, 1.0), fallback_rough=0.82, desat=0.0,
        ),
        "breech_steel": _pbr_surface(
            "Mat_Tank_BreechSteel", "ambientcg", "Metal009", hero, scale=3.80, tint=(0.060, 0.072, 0.092, 1.0),
            rough_mult=0.68, rough_range=(0.24, 0.35), norm_str=0.26, metallic=0.92, aniso=0.55, spec_ior=0.50,
            coat=0.08, coat_r=0.16, ao_dark=(0.005, 0.006, 0.008, 1.0), ao_dist=0.065,
            edge_col=(0.09, 0.10, 0.13, 1.0), edge_rough=0.18, fallback_col=(0.018, 0.022, 0.028, 1.0), fallback_rough=0.29, mill_str=0.10, desat=0.0,
        ),
        "breech_wedge": breech_wedge,
        "bore_steel": _pbr_surface(
            "Mat_Tank_BoreSteel", "ambientcg", "Metal049A", hero, scale=4.00, tint=(0.35, 0.38, 0.44, 1.0),
            rough_mult=0.80, rough_range=(0.24, 0.32), norm_str=0.24, metallic=0.88, aniso=0.58, spec_ior=0.54,
            coat=0.08, coat_r=0.16, ao_dark=(0.08, 0.09, 0.11, 1.0), ao_dist=0.035,
            edge_col=(0.56, 0.60, 0.68, 1.0), edge_rough=0.18, fallback_col=(0.34, 0.37, 0.42, 1.0), fallback_rough=0.28, mill_str=0.10, desat=0.0,
        ),
        "barrel_bore_dark": _pbr_surface(
            "Mat_Tank_BarrelBoreDark", "ambientcg", "Metal049A", hero, scale=4.00, tint=(0.14, 0.16, 0.19, 1.0),
            rough_mult=0.76, rough_range=(0.22, 0.30), norm_str=0.24, metallic=0.92, aniso=0.58, spec_ior=0.52,
            coat=0.08, coat_r=0.16, ao_dark=(0.014, 0.016, 0.020, 1.0), ao_dist=0.040,
            edge_col=(0.22, 0.25, 0.30, 1.0), edge_rough=0.18, fallback_col=(0.14, 0.16, 0.19, 1.0), fallback_rough=0.26, mill_str=0.10, desat=0.0,
        ),
        "chrome_piston": _pbr_surface(
            "Mat_Tank_ChromePiston", "ambientcg", "Metal009", hero, scale=3.40, tint=(0.56, 0.59, 0.64, 1.0),
            rough_mult=0.35, rough_range=(0.10, 0.18), norm_str=0.16, metallic=1.00, aniso=0.66, spec_ior=0.68,
            coat=0.18, coat_r=0.08, spec_tint=(0.56, 0.60, 0.66, 1.0), fallback_col=(0.56, 0.59, 0.64, 1.0), fallback_rough=0.14,
        ),
        "gunmetal_dark": _pbr_surface(
            "Mat_Tank_GunmetalDark", "ambientcg", "Metal032", hero, scale=3.40, tint=(0.068, 0.082, 0.104, 1.0),
            rough_mult=0.76, rough_range=(0.26, 0.36), norm_str=0.24, metallic=0.90, aniso=0.52, spec_ior=0.46,
            coat=0.06, coat_r=0.20, ao_dark=(0.004, 0.005, 0.006, 1.0), ao_dist=0.050,
            edge_col=(0.09, 0.10, 0.13, 1.0), edge_rough=0.20, fallback_col=(0.018, 0.022, 0.028, 1.0), fallback_rough=0.31, mill_str=0.09, desat=0.0,
        ),
        "combustible_case": _build_combustible_case(hero),
        "stub_brass": stub_brass,
        "tungsten_dart": tungsten_dart,
        "sabot_alu": _pbr_surface(
            "Mat_Tank_SabotAlu", "ambientcg", "Metal009", hero, scale=4.20, tint=(0.82, 0.85, 0.90, 1.0),
            rough_mult=0.52, rough_range=(0.24, 0.36), norm_str=0.28, metallic=0.84, aniso=0.56, spec_ior=0.60,
            coat=0.08, coat_r=0.16, ao_dark=(0.14, 0.16, 0.20, 1.0), ao_dist=0.024,
            edge_col=(0.94, 0.96, 1.0, 1.0), edge_rough=0.18, fallback_col=(0.78, 0.82, 0.88, 1.0), fallback_rough=0.28, mill_str=0.12,
        ),
        "gold_highlight": _pbr_surface(
            "Mat_Tank_GoldHighlight", "ambientcg", "Metal009", hero, scale=3.60, tint=(0.94, 0.66, 0.14, 1.0),
            rough_mult=0.30, rough_range=(0.10, 0.22), norm_str=0.22, metallic=0.98, aniso=0.56, spec_ior=0.66,
            coat=0.20, coat_r=0.06, spec_tint=(0.92, 0.72, 0.26, 1.0), fallback_col=(0.90, 0.64, 0.14, 1.0), fallback_rough=0.16,
        ),
        "stencil_brand": _build_stencil_mat("Mat_Tank_StencilBrand", (0.20, 0.19, 0.16, 1.0), (0.23, 0.22, 0.18, 1.0), hero, (0.72, 0.82), 0.10),
        "stencil_ordnance": _build_stencil_mat("Mat_Tank_StencilOrdnance", (0.68, 0.56, 0.16, 1.0), (0.74, 0.62, 0.20, 1.0), hero, (0.68, 0.82), 0.12),
        "stencil_black": _build_stencil_mat("Mat_Tank_StencilBlack", (0.006, 0.006, 0.006, 1.0), (0.010, 0.010, 0.010, 1.0), hero, (0.78, 0.86), 0.10),
        "hydraulic_blue": hyd_blue,
        "hydraulic_amber": hyd_blue,
        "desert_sand": TMS.build_desert_sand(env_root),
        "desert_rock": _pbr_surface(
            "Mat_Tank_DesertRock", "polyhaven", "aerial_rocks_04", env_root, scale=0.52, tint=(0.68, 0.54, 0.38, 1.0),
            rough_mult=1.06, rough_range=(0.84, 0.96), norm_str=0.92, metallic=0.0, spec_ior=0.18,
            ao_dark=(0.24, 0.18, 0.12, 1.0), ao_dist=0.32, fallback_col=(0.68, 0.54, 0.38, 1.0), fallback_rough=0.90,
        ),
    }
    mats.update(TMV.build_vfx_materials(local_roots))
    return mats
