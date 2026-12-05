"""airbag_materials.py — Thin V17 Cycles Material Facade for `car-airbag`."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mat_cabin import build_cabin_materials  # noqa: E402
from mat_pyro import build_pyro_materials  # noqa: E402

__all__ = ["build_all_materials"]


def build_all_materials(roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build and merge all Stage 1 cabin/exterior and Stage 2 pyro/VFX Cycles shaders."""
    local_roots = roots or {}
    mats: dict[str, Any] = {}
    mats.update(build_cabin_materials(local_roots))
    mats.update(build_pyro_materials(local_roots))
    # Cross-module safe material aliases (Lab_Hazard_Wall & Hub_Chrome exposed directly too)
    aliases = {
        "Asphalt_Track": "asphalt_pit_lane",
        "Seatbelt_Web": "Seatbelt_Webbing",
        "Dashboard_Plastic": "Dash_Plastic",
        "Horn_Pad_Plastic": "Dash_Plastic",
        "Lab_Wall": "Lab_Hazard_Wall",
        "Wheel_Metal": "Hub_Chrome",
    }
    for alias, target in aliases.items():
        if alias not in mats and target in mats:
            mats[alias] = mats[target]
    return mats
