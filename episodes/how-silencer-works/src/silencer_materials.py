"""silencer_materials.py — Thin Material Facade for `how-silencer-works`.

Merges hard-surface PBR/metal shaders from `mat_surfaces.py` (10 keys) and
signature cobalt X-ray glass & ballistic VFX shaders from `mat_optics.py` (7 keys).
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

from mat_optics import build_optical_materials  # noqa: E402
from mat_surfaces import build_surface_materials  # noqa: E402

__all__ = [
    "build_all_materials",
    "build_optical_materials",
    "build_surface_materials",
]


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build and return all 17 Cycles materials keyed for `how-silencer-works`."""
    roots = local_roots or {}
    mats: dict[str, bpy.types.Material] = {}
    mats.update(build_surface_materials(roots))
    mats.update(build_optical_materials(roots))
    return mats
