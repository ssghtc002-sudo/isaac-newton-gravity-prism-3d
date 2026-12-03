"""
vest_materials.py — Clean @zackdfilms-Style AAA PBR Shaders Facade for `how-bulletproof-vest-works`

Re-exports all shader builders (`mat_ballistics`, `mat_vest_layers`, `mat_vfx_labels`),
shared Blender 5.3.0 helpers (`mat_helpers`), `polish_pko_officer_materials` (`mat_officer`),
and assembles the full episode dictionary in `build_all_materials()`.
"""
from __future__ import annotations

from pathlib import Path
import sys
import bpy

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_ballistics import (  # noqa: E402
    build_brass_casing_material, build_copper_bullet_material,
    build_glock_polymer_material, build_glock_slide_material,
)
from mat_helpers import (  # noqa: E402
    _clamp_scalar_socket, _collect_mesh_descendants, _ensure_material_shadow_bypass,
    _find_principled_nodes, _get_bsdf_input, _insert_eye_iris_grade,
    _insert_skin_agx_grade, _insert_subtle_cycles_ao, _mix_rgba,
    _new_mat, _set_bsdf, _wrap_shadow_bypass,
)
from mat_officer import polish_pko_officer_materials  # noqa: E402
from mat_vest_layers import (  # noqa: E402
    build_kevlar_weave_material, build_outer_nylon_material, build_trauma_foam_material,
)
from mat_vfx_labels import (  # noqa: E402
    build_callout_label_materials, build_gunsmoke_material, build_impact_dust_material,
    build_impact_spark_material, build_muzzle_flame_core_material, build_muzzle_flash_material,
    build_plaque_obsidian_material, build_plaque_text_material,
)


def build_all_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {
        "copper_clean": build_copper_bullet_material("Mat_Copper_9mm_Clean", scarred=False),
        "copper_mushroom": build_copper_bullet_material("Mat_Copper_9mm_Mushroom", scarred=True),
        "glock_slide": build_glock_slide_material("Mat_Glock_Slide_Silver"),
        "glock_polymer": build_glock_polymer_material("Mat_Glock_Polymer"),
        "brass_casing": build_brass_casing_material("Mat_Brass_9mm"),
        "nylon": build_outer_nylon_material("Mat_Layer_OuterNylon"),
        "kevlar_1": build_kevlar_weave_material(
            "Mat_Kevlar_L1", (0.18, 0.10, 0.008, 1.0), (0.62, 0.38, 0.035, 1.0),
            weave_scale=46.0, bump_strength=0.68,
        ),
        "kevlar_2": build_kevlar_weave_material(
            "Mat_Kevlar_L2", (0.16, 0.088, 0.007, 1.0), (0.58, 0.35, 0.030, 1.0),
            weave_scale=48.0, bump_strength=0.68,
        ),
        "kevlar_3": build_kevlar_weave_material(
            "Mat_Kevlar_L3", (0.15, 0.082, 0.006, 1.0), (0.54, 0.32, 0.026, 1.0),
            weave_scale=50.0, bump_strength=0.68,
        ),
        "kevlar_net": build_kevlar_weave_material(
            "Mat_Kevlar_CatchNet", (0.14, 0.075, 0.006, 1.0), (0.66, 0.42, 0.040, 1.0),
            weave_scale=56.0, bump_strength=0.68,
        ),
        "foam": build_trauma_foam_material("Mat_Layer_TraumaFoam"),
        "kevlar_strand": build_kevlar_weave_material(
            "Mat_Kevlar_Strand", (0.21, 0.12, 0.010, 1.0), (0.66, 0.41, 0.038, 1.0),
            weave_scale=90.0, bump_strength=0.68,
        ),
        "muzzle_flame_core": build_muzzle_flame_core_material("Mat_MuzzleFlameCore"),
        "muzzle_flash": build_muzzle_flash_material("Mat_MuzzleFlash"),
        "gunsmoke_puff": build_gunsmoke_material("Mat_Gunsmoke_Puff"),
        # Beat 3 sleek 3D callout label materials
        "plaque_obsidian": build_plaque_obsidian_material("Mat_Plaque_Obsidian"),
        "plaque_text_silver": build_plaque_text_material(
            "Mat_Plaque_Text_Silver",
            base_color=(0.94, 0.96, 1.0, 1.0), emission_color=(0.92, 0.96, 1.0, 1.0),
            emission_strength=1.65, roughness=0.25,
        ),
        "plaque_text_gold": build_plaque_text_material(
            "Mat_Plaque_Text_Gold",
            base_color=(1.0, 0.80, 0.30, 1.0), emission_color=(1.0, 0.78, 0.25, 1.0),
            emission_strength=1.75, roughness=0.22,
        ),
        "plaque_text_cyan": build_plaque_text_material(
            "Mat_Plaque_Text_Cyan",
            base_color=(0.35, 0.90, 1.0, 1.0), emission_color=(0.30, 0.88, 1.0, 1.0),
            emission_strength=1.70, roughness=0.22,
        ),
        "leader_pin_cyan": build_plaque_text_material(
            "Mat_Leader_Pin_Cyan",
            base_color=(0.25, 0.85, 1.0, 1.0), emission_color=(0.25, 0.85, 1.0, 1.0),
            emission_strength=1.40, roughness=0.25,
        ),
        # Beat 2B direct vest-impact VFX materials
        "impact_spark": build_impact_spark_material("Mat_Impact_Spark"),
        "impact_dust": build_impact_dust_material("Mat_Impact_Dust"),
    }
    build_callout_label_materials(mats)
    return mats


__all__ = [
    "build_all_materials", "build_brass_casing_material", "build_copper_bullet_material",
    "build_glock_polymer_material", "build_glock_slide_material", "build_gunsmoke_material",
    "build_impact_dust_material", "build_impact_spark_material", "build_kevlar_weave_material",
    "build_muzzle_flame_core_material", "build_muzzle_flash_material",
    "build_outer_nylon_material", "build_plaque_obsidian_material",
    "build_plaque_text_material", "build_trauma_foam_material",
    "polish_pko_officer_materials",
]
