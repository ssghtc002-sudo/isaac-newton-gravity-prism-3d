"""
prd_materials.py — Thin Materials Facade for `prince-ruperts-drop`
Combines `mat_glass_metals` (9 PBR/metal/dispersion-glass shaders) and
`mat_vfx_stress` (11 thermal/polariscope/additive VFX shaders).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_glass_metals import (  # noqa: E402
    build_beaker_glass_mat, build_bullet_copper_mat, build_bullet_lead_mat,
    build_cold_water_mat, build_crystal_drop_mat, build_glass_metal_materials,
    build_glass_powder_mat, build_glass_shard_mat, build_slate_bench_mat,
    build_steel_clamp_mat,
)
from mat_vfx_stress import (  # noqa: E402
    build_armor_cyan_mat, build_arrow_mat, build_core_crimson_mat,
    build_crack_deflect_mat, build_impact_spark_mat, build_mach_streak_mat,
    build_molten_glass_mat, build_shock_ring_mat, build_torch_flame_mat,
    build_vfx_stress_materials, build_water_bubble_mat,
)


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build and return the complete material dictionary for `prince-ruperts-drop`."""
    roots = local_roots or {}
    mats = build_glass_metal_materials(roots)
    mats.update(build_vfx_stress_materials(roots))
    mats["clamp_steel"] = mats["steel_clamp"]
    return mats


__all__ = [
    "build_all_materials", "build_glass_metal_materials", "build_vfx_stress_materials",
    "build_slate_bench_mat", "build_steel_clamp_mat", "build_bullet_copper_mat",
    "build_bullet_lead_mat", "build_crystal_drop_mat", "build_cold_water_mat",
    "build_beaker_glass_mat", "build_glass_shard_mat", "build_glass_powder_mat",
    "build_molten_glass_mat", "build_armor_cyan_mat", "build_core_crimson_mat",
    "build_arrow_mat", "build_crack_deflect_mat", "build_torch_flame_mat",
    "build_impact_spark_mat", "build_shock_ring_mat", "build_water_bubble_mat",
    "build_mach_streak_mat",
]
