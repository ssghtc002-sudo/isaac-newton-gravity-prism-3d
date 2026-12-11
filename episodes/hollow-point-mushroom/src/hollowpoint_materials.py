"""hollowpoint_materials.py — V19 AgX Photoreal Bullet, Brass, Wet Asphalt & Tactical Warehouse Shaders (<= 240 lines).

Uses real cached 2K Poly Haven PBR maps (`asphalt_pit_lane`, `concrete_floor_worn_001`, `metal_plate`)
and delegates X-ray torso & organic AgX action VFX shaders to `hollowpoint_mat_vfx.py`.
"""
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
import hollowpoint_contract as C  # noqa: E402
import hollowpoint_mat_vfx as MV  # noqa: E402


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def _build_copper_jacket(hero: Any) -> bpy.types.Material:
    """Burnished 9mm JHP copper jacket: micro lathe bands + `Pointiness` bright sheared-petal edges."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Copper_Jacket", principled=True)
    vec = MV.obj_vec(nt, hero)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 145.0, 0.35
    wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 4.0, 2.0
    nt.links.new(vec, wave.inputs["Vector"])
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (280.0, 22.0, 22.0)), 1.6, detail=7.0, rough=0.58).outputs["Fac"]
    lathe = MV.mix_n(nt, "FLOAT", MV.noise(nt, vec, 95.0, detail=5.0).outputs["Fac"], 0.0, 1.0, a_sock=wave.outputs["Fac"], b_sock=grain)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_n = MV.noise(nt, vec, 210.0, detail=6.0, rough=0.60).outputs["Fac"]
    shear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.514, 0.572, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, edge_n, 0.25, 0.85, 0.48, 1.0), clamp=True)
    base_col = MV.mix_n(nt, "RGBA", lathe, (0.88, 0.42, 0.16, 1.0), (0.96, 0.50, 0.21, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", shear, (0.92, 0.46, 0.19, 1.0), (1.0, 0.74, 0.42, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", shear, 0.15, 0.08, a_sock=MV.map_range(nt, lathe, 0.18, 0.82, 0.11, 0.17)), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    MV.add_bump(nt, lathe, bsdf, 0.045, 0.00008)
    return mat


def _build_lead_core(hero: Any) -> bpy.types.Material:
    """Soft malleable silver-grey pure lead core with hammered compression micro-bump."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Lead_Core", principled=True)
    vec = MV.obj_vec(nt, hero)
    hammer = MV.domain_warped_noise(nt, vec, 85.0, 0.004, 160.0, detail=8.0, rough=0.66, dist=0.85)
    fine = MV.noise(nt, vec, 480.0, detail=7.0, rough=0.62).outputs["Fac"]
    height = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", hammer, v1=0.72), MV.math_n(nt, "MULTIPLY", fine, v1=0.28), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", hammer, (0.28, 0.30, 0.34, 1.0), (0.38, 0.40, 0.44, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, height, 0.20, 0.80, 0.32, 0.44), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.14), (("Coat Weight", "Clearcoat"), 0.08)))
    MV.add_bump(nt, height, bsdf, 0.22, 0.00032)
    return mat


def _build_brass_casing(hero: Any) -> bpy.types.Material:
    """Gleaming 9mm Luger brass casing ejecting hot from the Glock slide."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Brass_Casing", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (420.0, 18.0, 18.0)), 2.8, detail=7.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.98, 0.76, 0.24, 1.0)), (("Metallic",), 0.99), (("Anisotropic",), 0.24), (("Coat Weight", "Clearcoat"), 0.55), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.80, 0.08, 0.13), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.018, 0.00006)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp laser-etched titanium-white marking for `GOYAL S MO 9MM` on Glock slide & warehouse wall."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Brand_White", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, hero), 700.0, detail=5.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.95, 0.97, 1.0, 1.0)), (("Metallic",), 0.22), (("Roughness",), 0.26), (("Emission Color", "Emission"), (0.96, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.55)))
    MV.add_bump(nt, n, bsdf, 0.025, 0.00005)
    return mat


def _build_pbr_or_fallback(
    name: str, asset_id: str, coord_obj: Any, scale: float, tint_rgba: tuple[float, float, float, float],
    rough_mult: float, coat: float = 0.0, metallic: float = 0.0, fallback_rgba: tuple[float, float, float, float] = (0.06, 0.07, 0.08, 1.0),
) -> bpy.types.Material:
    """Load real 2K Poly Haven PBR maps from cache (with clean procedural fallback if offline)."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0_assets.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=0.90, roughness_mult=rough_mult, tint_rgba=tint_rgba, coord_object=coord_obj,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if coat > 0.0:
                MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.09)))
            if metallic > 0.0 and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = metallic
        return mat
    except Exception:
        mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
        n = MV.noise(nt, MV.obj_vec(nt, coord_obj), 8.0 * scale, detail=7.0, rough=0.62).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", n, fallback_rgba, (fallback_rgba[0] * 1.4, fallback_rgba[1] * 1.4, fallback_rgba[2] * 1.4, 1.0)), bsdf.inputs["Base Color"])
        MV.set_bsdf(bsdf, ((("Metallic",), metallic), (("Roughness",), 0.36 * rough_mult), (("Coat Weight", "Clearcoat"), coat)))
        MV.add_bump(nt, n, bsdf, 0.14, 0.002)
        return mat


def _build_emissive_lamp(name: str, rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (*rgb, 1.0)), (("Roughness",), 0.18), (("Emission Color", "Emission"), (*rgb, 1.0)), (("Emission Strength",), strength)))
    return mat


def _build_warehouse_steel(coord_obj: Any) -> bpy.types.Material:
    """Smooth dark brushed architectural gunmetal steel (ZERO diamond tread-plate chevrons)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Warehouse_Steel", principled=True)
    brush = MV.noise(nt, MV.obj_vec(nt, coord_obj, (1.5, 45.0, 45.0)), 3.2, detail=7.0, rough=0.60).outputs["Fac"]
    macro = MV.noise(nt, MV.obj_vec(nt, coord_obj), 2.2, detail=4.0, rough=0.50).outputs["Fac"]
    tone = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", brush, v1=0.65), MV.math_n(nt, "MULTIPLY", macro, v1=0.35), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", tone, (0.028, 0.036, 0.046, 1.0), (0.052, 0.064, 0.078, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, tone, 0.20, 0.80, 0.26, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.86), (("Anisotropic",), 0.42), (("Coat Weight", "Clearcoat"), 0.10)))
    MV.add_bump(nt, brush, bsdf, 0.045, 0.0004)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all photoreal PBR surface, warehouse environment, X-ray torso & AgX action VFX materials."""
    hero = _pick_hero_root(local_roots)
    env_root = local_roots.get("lab") or hero
    mats: dict[str, Any] = {
        "copper_jacket": _build_copper_jacket(hero),
        "lead_core": _build_lead_core(hero),
        "brass_casing": _build_brass_casing(hero),
        "brand_white": _build_brand_white(hero),
        "asphalt_floor": _build_pbr_or_fallback(
            "Mat_HP_Wet_Asphalt", C.ASSET_IDS["pbr_floor"], env_root,
            scale=0.35, tint_rgba=(0.24, 0.27, 0.32, 1.0), rough_mult=0.46, coat=0.68,
            fallback_rgba=(0.032, 0.036, 0.044, 1.0),
        ),
        "concrete_wall": _build_pbr_or_fallback(
            "Mat_HP_Warehouse_Concrete", C.ASSET_IDS["pbr_wall"], env_root,
            scale=0.28, tint_rgba=(0.24, 0.27, 0.32, 1.0), rough_mult=0.92, coat=0.0,
            fallback_rgba=(0.045, 0.052, 0.062, 1.0),
        ),
        "warehouse_steel": _build_warehouse_steel(env_root),
        "lamp_amber": _build_emissive_lamp("Mat_HP_Lamp_Amber", (1.0, 0.54, 0.14), 12.0),
        "lamp_teal": _build_emissive_lamp("Mat_HP_Lamp_Teal", (0.18, 0.76, 1.0), 9.0),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
