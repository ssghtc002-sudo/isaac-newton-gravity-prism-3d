"""
chip_materials.py — Modular Cycles Material Facade for `impossible-ai-chip`:
"Why Is This AI Chip Almost Impossible to Copy?" (V17 Hybrid Photoreal 4K).

Delegates surface/metal PBR shaders & Blender 5.3 node helpers to `mat_nodes.py`
and calibrated AgX-safe silicon/optical/laser-plasma shaders to `mat_optics.py`.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chip_contract as C  # noqa: E402
from mat_nodes import (  # noqa: E402
    _pick_root,
    build_surface_materials,
    make_ai_block_material,
)
from mat_optics import build_optical_materials  # noqa: E402

__all__ = [
    "build_all_materials",
    "make_ai_block_material",
]


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """
    Build and return the complete 23 + 6 dictionary of photorealistic & animated
    local-space Cycles shaders for Stage 1 (Maker Workbench) and Stage 2 (Vacuum LPP Chamber).
    """
    roots = local_roots or {}
    mats: dict[str, Any] = {}
    mats.update(build_surface_materials(roots))
    mats.update(build_optical_materials(roots))

    for blk in C.AI_BLOCKS:
        b_slug = str(blk["slug"])
        b_root = _pick_root(roots, f"ai_block_{b_slug}", b_slug, "ai_blocks", "cuda")
        mats[f"ai_block_{b_slug}"] = make_ai_block_material(
            b_slug,
            tuple(blk["col_srgb"]),
            b_root,
        )

    return mats
