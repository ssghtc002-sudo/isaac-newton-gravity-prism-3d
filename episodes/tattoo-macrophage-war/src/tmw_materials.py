"""
tmw_materials.py — Thin V2 Materials Facade for `tattoo-macrophage-war` (32 materials total)
Combines `mat_skin_cells` (13 cell/micro-anatomy shaders), `mat_ink_laser` (15 ink/pen/laser shaders),
V3 `mat_vessels` (12 vessel/blood/RBC/collagen-bundle shaders) and V4 `mat_skin_atlas`
(10 atlas tissue-layer shaders incl. NEW `adipocyte`, `muscle_fiber`, `deep_fascia`; built LAST so its keys win).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_ink_laser import (  # noqa: E402
    build_dermal_cavern_bg_mat, build_ink_laser_materials, build_laser_beam_1064_mat,
    build_laser_caustic_spot_mat, build_laser_core_white_mat, build_laser_halo_ruby_mat,
    build_laser_nozzle_body_mat, build_laser_status_cyan_mat, build_needle_steel_mat,
    build_pen_cartridge_clear_mat, build_pen_gold_accent_mat, build_shockwave_ring_mat,
    build_studio_backdrop_mat, build_tattoo_grip_metal_mat, build_tattoo_ink_boulder_mat,
    build_tattoo_ink_surface_mat,
)
from mat_vessels import PALETTE as VESSEL_PALETTE, build_vessel_materials  # noqa: E402
from mat_skin_cells import (  # noqa: E402
    build_capillary_artery_mat, build_capillary_vein_mat, build_hair_follicle_mat, build_lymph_fluid_particle_mat,
    build_lymph_vessel_wall_mat, build_macrophage_nucleus_mat, build_skin_cell_materials, build_sweat_gland_mat,
)
from mat_skin_atlas import (  # noqa: E402
    ATLAS as SKIN_ATLAS_PALETTE, build_adipocyte_mat, build_collagen_fiber_mat, build_deep_fascia_mat,
    build_dermis_tissue_mat, build_epidermis_flake_mat, build_epidermis_top_mat, build_hypodermis_fat_mat,
    build_muscle_fiber_mat, build_skin_atlas_materials, build_stratum_corneum_mat,
)

def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build and return the complete 48-material dictionary for `tattoo-macrophage-war`."""
    roots = local_roots or {}
    mats = build_skin_cell_materials(roots)
    mats.update(build_ink_laser_materials(roots))
    mats.update(build_vessel_materials(roots))
    mats.update(build_skin_atlas_materials(roots))  # V4 atlas tissue layers LAST -> override any same-name keys
    return mats

__all__ = [
    "build_all_materials", "build_skin_cell_materials", "build_ink_laser_materials", "build_vessel_materials", "VESSEL_PALETTE",
    "build_skin_atlas_materials", "SKIN_ATLAS_PALETTE", "build_adipocyte_mat", "build_muscle_fiber_mat", "build_deep_fascia_mat",
    "build_epidermis_top_mat", "build_epidermis_flake_mat", "build_dermis_tissue_mat",
    "build_hypodermis_fat_mat", "build_collagen_fiber_mat", "build_macrophage_nucleus_mat",
    "build_lymph_vessel_wall_mat", "build_lymph_fluid_particle_mat", "build_stratum_corneum_mat",
    "build_capillary_artery_mat", "build_capillary_vein_mat", "build_hair_follicle_mat",
    "build_sweat_gland_mat", "build_tattoo_ink_boulder_mat", "build_tattoo_ink_surface_mat",
    "build_needle_steel_mat", "build_tattoo_grip_metal_mat", "build_laser_nozzle_body_mat",
    "build_laser_beam_1064_mat", "build_shockwave_ring_mat", "build_studio_backdrop_mat",
    "build_dermal_cavern_bg_mat", "build_pen_gold_accent_mat", "build_pen_cartridge_clear_mat",
    "build_laser_core_white_mat", "build_laser_halo_ruby_mat", "build_laser_status_cyan_mat",
    "build_laser_caustic_spot_mat",
]
